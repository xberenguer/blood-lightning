"""Optional offline test. Uses private sockets, virtual outputs and fake LED files."""
import os, sys, time, signal, subprocess as sp, tempfile, contextlib
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import build

@contextlib.contextmanager
def child(argv,env,d,stop=signal.SIGTERM,**kwargs):
    p = sp.Popen(argv,cwd=d,env=env,**kwargs)
    try:
        yield p
    finally:
        if p.poll() is None:
            p.send_signal(stop)
            try: p.wait(timeout=3)
            except sp.TimeoutExpired:
                p.kill()
                p.wait()

def integration(d):
    displays = '--displays' in sys.argv
    # Use an allowlist so no real desktop socket or inherited Wayland FD
    # can participate. All children run in this private temp directory.
    env=dict(PATH='/usr/bin',HOME=str(d),TMPDIR=str(d),XDG_RUNTIME_DIR=str(d),
        XDG_CONFIG_HOME=str(d/'config'),XDG_CACHE_HOME=str(d/'cache'),XDG_STATE_HOME=str(d/'state'),
        XDG_DATA_HOME=str(d/'data'),WLR_BACKENDS='headless',WLR_HEADLESS_OUTPUTS='2' if displays else '1',
        WLR_RENDERER='pixman',GDK_BACKEND='wayland',GSK_RENDERER='cairo',GTK_A11Y='none',
        GSETTINGS_BACKEND='memory',DBUS_SESSION_BUS_ADDRESS='unix:path='+str(d/'absent'),
        DBUS_SYSTEM_BUS_ADDRESS='unix:path='+str(d/'absent'))
    build.stage(d)
    k=d/'src/keyboard.blood'
    k.write_text(k.read_text().replace('/sys/class/leds/kbd_backlight/', 'dummy/'))
    assert '/sys/' not in k.read_text()
    (d/'dummy').mkdir()
    (d/'dummy/max_brightness').write_text('255\n')
    saved=d/'dummy/brightness'
    saved.write_text('73\n')
    win=d/'src/window.blood'
    win.write_text(win.read_text().replace(
        '    prepare(a,storm)\n    present_frame', '    storm.start = 15\n    prepare(a,storm)\n    present_frame').replace(
        'if !sync(mut k,flash.keys)', 'let observed:[u8;8] = [(tick>>16).to_u8(),((tick>>8)&255).to_u8(),(tick&255).to_u8(),(flash.exposure&255).to_u8(),(flash.exposure>>8).to_u8(),flash.sky,flash.bolt,flash.keys]\n        let _ = Sys.out(1,observed)\n        if !sync(mut k,flash.keys)'))
    repeated = '--repeat' in sys.argv
    seed = 23 if repeated else 6603
    main=d/'src/main.blood'
    main.write_text(main.read_text().replace('open_sky(launch_seed())',f'open_sky({seed}u64)'))
    assert 'storm.start = 15' in win.read_text()
    exe=build.compile_in(d)
    assert b'/sys/' not in exe.read_bytes()
    (d/'sway.conf').write_text('xwayland disable\nswaybg_command -\noutput HEADLESS-1 mode 960x624\n')
    if displays:
        with (d/'sway.conf').open('a') as config:
            config.write('output HEADLESS-1 position 165 540\noutput HEADLESS-2 mode 1290x540 position 0 0\n')
    (d/'test.conf').write_text(f'''<busconfig>
      <type>session</type><listen>unix:path={d}/test.bus</listen>
      <policy context="default"><allow user="*"/><allow own="*"/>
      <allow send_destination="*"/><allow receive_sender="*"/></policy>
      </busconfig>''')
    with contextlib.ExitStack() as pool:
        def log(name):
            return pool.enter_context((d/name).open('wb'))
        compositor=pool.enter_context(child(['sway','-c',d/'sway.conf'],env,d,stderr=log('sway.log')))
        for _ in range(150):
            sockets=[p for p in d.glob('wayland-*') if p.is_socket()]
            if sockets: break
            if compositor.poll() is not None: raise RuntimeError((d/'sway.log').read_text())
            time.sleep(.02)
        assert len(sockets)==1 and sockets[0].parent==d
        env['WAYLAND_DISPLAY']=str(sockets[0])
        def toggle_output(action):
            # Only ever send layout changes to this temporary compositor.
            ipc=next(p for p in d.glob('sway-ipc.*.sock') if p.is_socket())
            assert ipc.parent==d and str(compositor.pid) in ipc.name
            sp.run(['swaymsg','-s',str(ipc),'output','HEADLESS-2',action],
                   env=env,cwd=d,stdout=sp.DEVNULL,check=True,timeout=2)

        bus=pool.enter_context(child(['dbus-daemon','--nofork','--config-file='+str(d/'test.conf'),'--print-address=1'],env,d,stdout=sp.PIPE))
        address=bus.stdout.readline().decode().strip()
        assert address.startswith('unix:path='+str(d/'test.bus'))
        os.environ.clear()
        os.environ.update(env)
        from gi.repository import Gio, GLib
        conn=Gio.DBusConnection.new_for_address_sync(address,Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT|Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,None,None)
        env['DBUS_SYSTEM_BUS_ADDRESS']=address
        info=Gio.DBusNodeInfo.new_for_xml('''<node><interface name="org.freedesktop.login1.Session">
        <method name="SetBrightness"><arg type="s" direction="in"/><arg type="s" direction="in"/>
        <arg type="u" direction="in"/></method></interface></node>''')
        values=[]
        def reply(conn,sender,path,iface,name,params,inv):
            group,key,value=params.unpack()
            assert (group,key,name)==('leds','kbd_backlight','SetBrightness')
            values.append(value)
            if case=='error' and len(values)==2:
                inv.return_dbus_error('org.freedesktop.DBus.Error.Failed','simulated write failure')
            else:
                inv.return_value(GLib.Variant('()',()))
        conn.register_object('/org/freedesktop/login1/session/auto',info.interfaces[0],reply,None,None)
        result=conn.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus','RequestName',
            GLib.Variant('(su)',('org.freedesktop.login1',0)),None,0,1000,None)
        assert result.unpack()==(1,)
        loop=GLib.MainContext.default()

        for case,limit,sig in [('preview',1.2,signal.SIGINT),('wallpaper',3.5,signal.SIGTERM),
                               ('interrupt',1.8,signal.SIGINT),('hangup',1.8,signal.SIGHUP),
                               ('error',1.8,signal.SIGTERM),('invalid',.5,signal.SIGTERM),
                               ('release-preview',1.1,signal.SIGTERM)]:
            values.clear()
            if case=='invalid': saved.write_text('invalid\n')
            release=case=='release-preview'
            argv=[build.ROOT/'dist/blood-lightning'] if release else [exe]+([] if case=='preview' else ['wallpaper'])
            trace=d/(case+'.log')
            record=case=='wallpaper' and '--record' in sys.argv
            with contextlib.ExitStack() as run:
                if record:
                    run.enter_context(child(['wf-recorder','--no-dmabuf','-o','HEADLESS-1','-c','libx264','-p','threads=1','-p','preset=ultrafast','-f',d/'test.mkv'],env,d,signal.SIGINT,stderr=log('recorder.log'),stdout=sp.DEVNULL))
                    if displays:
                        run.enter_context(child(['wf-recorder','--no-dmabuf','-o','HEADLESS-2','-c','libx264','-p','threads=1','-p','preset=ultrafast','-f',d/'second.mkv'],env,d,signal.SIGINT,stderr=log('second.log'),stdout=sp.DEVNULL))
                    time.sleep(.12)
                p=run.enter_context(child(argv,dict(env,WAYLAND_DEBUG='client'),d,stderr=log(trace.name),stdout=sp.PIPE))
                start=time.monotonic()
                # Keep generation/startup separate from the playback window.
                # The release preview also announces its first Wayland surface.
                ready=None
                marker=b'get_toplevel(' if 'preview' in case else b'get_layer_surface('
                toggled=0
                sent=False
                while p.poll() is None:
                    while loop.iteration(False): pass
                    now=time.monotonic()
                    if ready is None:
                        if marker not in trace.read_bytes():
                            if now-start>10: raise TimeoutError(case+' startup')
                            time.sleep(.01)
                            continue
                        ready=now
                    elapsed=now-ready
                    if displays and case=='wallpaper':
                        if not toggled and elapsed>1.7:
                            toggle_output('disable')
                            toggled=1
                        if toggled==1 and elapsed>2.35:
                            toggle_output('enable')
                            toggled=2
                    if not sent and (elapsed>=limit or (case in ('interrupt','hangup') and len(values)>4)):
                        p.send_signal(sig)
                        sent=True
                    if elapsed>limit+2: raise TimeoutError(case)
                    time.sleep(.0008)
                frames=p.stdout.read()
            debug=trace.read_text(errors='replace')
            assert p.returncode==(1 if case=='error' else 0), (case,p.returncode,debug[-1300:])
            assert 'CRITICAL' not in debug and 'protocol error' not in debug
            measured=[]
            assert len(frames)%8==0
            observed=set()
            for i in range(0,len(frames),8):
                tick=int.from_bytes(frames[i:i+3],'big')
                key=frames[i+7]
                assert frames[i+3]<=6 and frames[i+4]==0
                if not repeated and tick < 15+72:
                    age=tick-15
                    assert frames[i+3]==sum(age>=n for n in (0,20,23,25,28,34)),(tick,frames[i+3])
                if frames[i+3]==0: assert frames[i+5:i+8]==bytes(3)
                observed.add(int.from_bytes(frames[i+3:i+5],'little'))
                if not measured or measured[-1]!=key: measured.append(key)
            if 'preview' in case:
                assert not values and 'get_layer_surface(' not in debug and 'get_toplevel(' in debug
                if not release: assert max(measured)>0
            else:
                assert any('get_layer_surface(' in l and ', 1, "blood-lightning"' in l for l in debug.splitlines())
                assert 'set_keyboard_interactivity(0)' in debug and 'set_input_region(wl_region' in debug
                if case=='invalid':
                    assert not values and 'Keyboard unavailable' in debug
                else:
                    assert values==measured+[73], (case,values,measured)
                    if case=='wallpaper':
                        if displays:
                            # Two initial outputs, one while disconnected,
                            # then two again, with the same keyboard stream.
                            surfaces=[l for l in debug.splitlines() if 'get_layer_surface(' in l and '"blood-lightning"' in l]
                            assert toggled==2 and len(surfaces)>=5, surfaces
                            # When an output closes gtk-layer-shell can briefly
                            # remap its old surface without an output. Verify
                            # the stable assignments and that remaps are freed.
                            import re
                            targets=[]
                            for line in surfaces:
                                match=re.search(r'new id (zwlr_layer_surface_v1#\d+), wl_surface#\d+, (wl_output#\d+|nil)',line)
                                assert match, line
                                obj,output=match.groups()
                                if output=='nil':
                                    assert obj+'.destroy()' in debug.split(line,1)[1]
                                else:
                                    targets.append(output)
                            assert len(targets)==5, targets
                            first,second,solo,third,fourth=targets
                            assert first!=second and third!=fourth, targets
                            assert solo in (first,second) and solo in (third,fourth)
                            assert '.closed()' in debug
                            print('Dual display surfaces',len(surfaces),flush=True)
                        assert 70<=max(values)<=255 and len(values)>12
                        if repeated:
                            # Seed 23 has a second discharge five ticks after
                            # the first. Require a dip in all three signals.
                            import itertools
                            near=[frames[j:j+8] for j in range(0,len(frames),8)
                                  if int.from_bytes(frames[j:j+3],"big")<15+45]
                            assert {f[3] for f in near}=={0,1}
                            for k in (5,6,7):
                                signal_levels=[f[k] for f in near]
                                peak=max(signal_levels)
                                rises=[high for high,_ in itertools.groupby(
                                    level*2>=peak for level in signal_levels) if high]
                                assert len(rises)==2, (k,signal_levels)
                        else:
                            assert set(range(7))<=observed
            print(case,'exposures',sorted(observed),'frames',len(frames)//8,'LED writes',len(values),'peak',max(values,default=0),'final',values[-1:] or 'untouched',flush=True)
        conn.close_sync(None)

if __name__=='__main__':
    if '--record' in sys.argv:
        d=Path(tempfile.mkdtemp(dir='/tmp',prefix='.blood-lightning-record-'))
        print('Private test directory',d,flush=True)
        integration(d)
    else:
        with tempfile.TemporaryDirectory(dir='/tmp',prefix='.blood-lightning-test-') as tmp:
            integration(Path(tmp))
