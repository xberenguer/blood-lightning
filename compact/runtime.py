"""Size passes shared by the native and WebAssembly builds, for Blood 0.0.22."""
import re

def shrink(ir, native=False):
    # Blood 0.0.22 emits the crash unwinder and a process-exit pool flush
    # even for a program with no Blood heap buffers. Drop those two roots.
    # Keep the checks, replacing verbose fatal diagnostics with llvm.trap.
    entry, = ir.glob('*-entry.ll')
    runtime, = ir.glob('*-rt.ll')
    def edit(path,pattern,repl):
        s,n = re.subn(pattern,repl,path.read_text(),flags=re.M)
        if not n:
            raise RuntimeError("Unexpected compiler IR, use Blood 0.0.22")
        path.write_text(s)
    edit(entry,r'^  call fastcc i8 @blood\$std\.rt\.buf_flush\$.*$', '')
    edit(runtime,r'^@llvm.global_ctors = .*@__blood_rt_init.*$', 'declare void @llvm.trap()')
    edit(runtime,r'^(define hidden void @__blood_trap_.*\{)\n(?:[^\n]*\n)*?^\}',r'\1\n  call void @llvm.trap()\n  unreachable\n}')
    edit(runtime,r'^(define hidden void @__blood_blame\(.*\{)\n(?:[^\n]*\n)*?^\}',r'\1\n  ret void\n}')
    layout=next(x for x in entry.read_text().splitlines() if x.startswith("target datalayout"))
    if 'target datalayout' not in runtime.read_text():
        runtime.write_text(layout+'\n'+runtime.read_text())
    for path in ir.glob('*.ll'):
        s=path.read_text()
        s=re.sub(r'^(define .*?) align 64 #',r'\1 #',s,flags=re.M)
        # Inline the checked pointer operations in the inner pixel loops.
        s=re.sub(r'^(define .*@blood\$std\.ffi\..*) #0 \{', r'\1 alwaysinline #0 {',s,flags=re.M)
        # Keep normal loop optimization on the native per-pixel code.
        # All cold functions and the offline web target optimize for space.
        if native:
            def optimize(m):
                hot = re.search(r'\.(draw|field|edge|gradients|sample_at|strip|dim|present_frame)\$', m[1])
                return m[1]+('' if hot else ' minsize optsize')+' #0 {'
            s=re.sub(r'^(define .*?) #0 \{',optimize,s,flags=re.M)
        else:
            s=s.replace('attributes #0 = { nounwind','attributes #0 = { minsize optsize nounwind')
        path.write_text(s)
