"""Native size passes for Blood 0.0.22 on ARM64 Linux."""
import re

def shrink(ir):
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
    # The program never switches threads within a function. Spell out
    # the address of this thread's private runtime block so LLVM can
    # eliminate unused fields. Retain thread-local storage and all checks.
    if '@__blood_rt_tls = hidden thread_local(initialexec)' not in runtime.read_text():
        raise RuntimeError("Unexpected runtime block")
    def optimize(m):
        hot = re.search(r'\.(draw|field|edge|gradients|sample_at|strip|dim|present_frame)\$', m[1])
        return m[1]+('' if hot else ' minsize optsize')+' #0 {'

    for path in ir.glob('*.ll'):
        s=path.read_text()
        s=re.sub(r'^(define .*?) align 64 #',r'\1 #',s,flags=re.M)
        # Inline the checked pointer operations in the inner pixel loops.
        s=re.sub(r'^(define .*@blood\$std\.ffi\..*) #0 \{', r'\1 alwaysinline #0 {',s,flags=re.M)
        s=s.replace('call ptr @llvm.threadlocal.address.p0(ptr @__blood_rt_tls)',
                    'getelementptr i8, ptr @__blood_rt_tls, i64 0')
        s=re.sub(r'^(define .*?) #0 \{',optimize,s,flags=re.M)
        path.write_text(s)
