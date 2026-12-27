"""Project actual 3D solutions through the wallpaper in an isolated temporary build."""
import subprocess as sp,sys,tempfile,runpy
from pathlib import Path
import numpy as np
from leader import EXE,grow
from leader_study import setup,TAGS

F=Path(__file__).resolve().parent
ROOT=F.parent
OUT=EXE.parent
def scene(work):
    sys.path.insert(0,str(ROOT))
    program=runpy.run_path(str(ROOT/'build.py'))
    program['stage'](work)
    src=work/'src'
    for f in list(src.glob('*tests.blood'))+[src/'window.blood',src/'keyboard.blood']:f.unlink()
    pkg=work/'package.blood'
    pkg.write_text(pkg.read_text().replace('"write"','"read", "write"'))
    with (src/'bolts.blood').open('a')as f:f.write('\n'+(F/'leader_view.blood.in').read_text())
    p=src/'main.blood'
    start=p.read_text().split('pub fn warn')[0].replace('data:[u8]','data:u64,length:u64').replace('service Sys {','service Sys {\n    fn input(fd:i32,p:u64,n:u64) -> i64 = "read"')
    p.write_text(start+'''
pub fn main() -> u8 {
    provide { Sys,std.Unsafe } {
        let a=open_sky(1536649596)
        defer { close_sky(a) }
        let c=canvas()
        defer { close_canvas(c) }
        let pixels=std.ffi.MutPtr.from_raw<u32>(Sys.alloc(WIDTH*HEIGHT*4))
        defer { Sys.free(pixels.raw()) }
        let row=std.ffi.MutPtr.from_raw<f32>(Sys.alloc(4*4*256))
        defer { Sys.free(row.raw()) }
        let length=std.ffi.MutPtr.from_raw<u64>(Sys.alloc(8))
        defer { Sys.free(length.raw()) }
        if Sys.input(0,length.raw(),8)!=8 { return 1 }
        let n=length.read_at(0)
        if n>255 { return 2 }
        if n>0 {
            if Sys.input(0,row.raw(),n*16)!=(n*16).to_i64() { return 3 }
            project_leader(a,row,n)
        }
        draw(c,a,64565,Cue { exposure:1,sky:98,bolt:if n>0 { 165 } else { 0 },keys:0 },pixels)
        let _=Sys.out(1,pixels.raw(),WIDTH*HEIGHT*4)
        0
    }
}
''')
    return program['compile_in'](work)

def render(exe,tree,scale="960:624",quality=3):
    azimuth=np.deg2rad(23.)
    x,y,z=tree.xyz.T
    coords=np.column_stack((255.5+(x*np.cos(azimuth)+y*np.sin(azimuth))/18,118.5-(z-6000)/25.2))
    edges=np.stack((tree.parent[1:],np.arange(1,len(x))),axis=1)
    segments=coords[edges].astype('<f4')
    blob=len(edges).to_bytes(8,'little')+segments.tobytes()
    assert len(blob)<=4096
    plane=sp.check_output([exe],input=blob,timeout=15)
    assert len(plane)==2560*1664*4
    img=sp.check_output(['ffmpeg','-v','error','-nostdin','-threads','1','-filter_threads','1','-pix_fmt','rgba','-video_size','2560x1664','-f','rawvideo','-i','pipe:0','-vf',f'scale={scale}:flags=lanczos','-frames:v','1','-threads','1','-q:v',str(quality),'-f','mjpeg','-'],input=plane)
    return img
if __name__=='__main__':
    with tempfile.TemporaryDirectory()as tmp:
        exe=scene(Path(tmp))
        for tag in TAGS:
            t=grow(**setup(tag),seed=12710)
            image=render(exe,t)
            (OUT/('leader-'+tag+'.jpg')).write_bytes(image)
            print(tag,len(t.xyz),len(image))
