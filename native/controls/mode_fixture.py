#!/usr/bin/env python3
"""Synthetic controller only: real broker, mode lease and dry-run mapper.

No microphone, physical input reads, application actions or keyboard logging.
The fixture uses a private runtime directory and never changes the normal lease.
"""
import json
import os
from pathlib import Path
import queue
import subprocess
import tempfile
import threading
import time
from evdev import UInput, InputDevice, ecodes as E, AbsInfo
from odin_controls import request


def wait_for(check, seconds=8):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            if check(): return
        except (OSError, RuntimeError, ValueError): pass
        time.sleep(.03)
    raise AssertionError('Fixture state did not arrive')


def main():
    keys = [E.BTN_SOUTH,E.BTN_EAST,E.BTN_TR,E.BTN_TL,E.BTN_BACK,E.BTN_MODE,E.BTN_SELECT,E.BTN_START,E.BTN_THUMBL]
    axes = {c:AbsInfo(0,-1408,1408,0,0,0) for c in (E.ABS_X,E.ABS_Y,E.ABS_RX,E.ABS_RY)}
    axes.update({c:AbsInfo(0,0,1552,0,0,0) for c in (E.ABS_Z,E.ABS_RZ)})
    pad = UInput({E.EV_KEY:keys,E.EV_ABS:list(axes.items())},name='Odin Controls Test Pad')
    reader = InputDevice(pad.device.path)
    paddles = UInput({E.EV_KEY:[E.BTN_TRIGGER_HAPPY1,E.BTN_TRIGGER_HAPPY2]}, name='Odin Controls Test Paddles')
    broker = mapper = None
    records = []
    with tempfile.TemporaryDirectory(prefix='odin-mode-fixture-') as directory:
        previous_runtime = os.environ.get('XDG_RUNTIME_DIR')
        runtime = Path(directory)/'runtime';runtime.mkdir(mode=0o700)
        os.environ['XDG_RUNTIME_DIR'] = str(runtime)
        try:
            config = Path(directory)/'mapper.json'
            gate = Path(os.environ['XDG_RUNTIME_DIR'])/'odin-controls/gamepad-mode.json'
            config.write_text(json.dumps({'device':{'match':['Odin Controls Test Pad'],'mode_gate':str(gate)},
                'bindings':[{'combo':'MODE','keys':'SUPER+RETURN'},{'combo':'BACK_BUTTON','keys':'F9'},{'combo':'L','keys':'A'},{'combo':'THUMBL','keys':'B'}]}))
            assets=Path(__file__).resolve().parent
            broker=subprocess.Popen(['python3',str(assets/'daemon.py'),'--test-pad'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            wait_for(lambda:request('status')['controller'])
            plugin=Path(os.environ.get('ODIN_MAPPER_FIXTURE_PLUGIN', str(Path.home()/'.config/omarchy/plugins/co.klair.controller-control')))
            env=dict(os.environ,PYTHONPATH=str(plugin),CONTROLLER_CONTROL_PID_FILE=str(Path(directory)/'mapper.pid'))
            mapper=subprocess.Popen(['python3','-m','engine','--config',str(config),'daemon','--dry-run'],env=env,stdout=subprocess.PIPE,text=True)
            def collect():
                for line in mapper.stdout:
                    records.append(json.loads(line))
            thread=threading.Thread(target=collect,daemon=True);thread.start()
            wait_for(lambda:any(r.get('event')=='connected' for r in records))
            def press(code,value):
                pad.write(E.EV_KEY,code,value);pad.syn();time.sleep(.06)
            def tap(code):
                press(code,1);press(code,0)
            def fires():return sum(r.get('event')=='fire' for r in records)
            for code in (E.BTN_MODE,E.BTN_BACK,E.BTN_TL):tap(code)
            time.sleep(.2);assert fires()==0
            assert not request('status')['grabbed']
            raw=list(reader.read());assert any(e.type==E.EV_KEY and e.code==E.BTN_BACK for e in raw)
            # The previous Select+Start game combination cannot change mode.
            press(E.BTN_SELECT,1);press(E.BTN_START,1);time.sleep(.9)
            press(E.BTN_SELECT,0);press(E.BTN_START,0)
            assert not request('status')['os_mode']
            press(E.BTN_SOUTH,1);press(E.BTN_TR,1);time.sleep(5.2)
            assert request('status')['mode']=='game'
            press(E.BTN_SOUTH,0);press(E.BTN_TR,0)
            def paddle(code,value):
                paddles.write(E.EV_KEY,code,value);paddles.syn();time.sleep(.08)
            def cycle():
                paddle(E.BTN_TRIGGER_HAPPY2,1);paddle(E.BTN_TRIGGER_HAPPY2,0)
            # Wrong order cannot cycle, including both paddles held at once.
            paddle(E.BTN_TRIGGER_HAPPY2,1);paddle(E.BTN_TRIGGER_HAPPY1,1)
            assert request('status')['mode']=='game'
            paddle(E.BTN_TRIGGER_HAPPY1,0);paddle(E.BTN_TRIGGER_HAPPY2,0)
            paddle(E.BTN_TRIGGER_HAPPY1,1);cycle()
            wait_for(lambda:request('status')['mode']=='os')
            wait_for(lambda:json.loads(gate.read_text())['mapper_allowed'])
            time.sleep(.15)
            for code in (E.BTN_MODE,E.BTN_BACK,E.BTN_TL,E.BTN_THUMBL):tap(code)
            wait_for(lambda:fires()==4)
            cycle()
            wait_for(lambda:request('status')['mode']=='pointer' and request('status')['grabbed'])
            assert not json.loads(gate.read_text())['mapper_allowed']
            before=fires();tap(E.BTN_THUMBL);time.sleep(.2);assert fires()==before
            cycle()
            wait_for(lambda:request('status')['mode']=='game' and not request('status')['grabbed'])
            for code in (E.BTN_MODE,E.BTN_BACK,E.BTN_TL):tap(code)
            time.sleep(.2);assert fires()==before
            cycle()
            wait_for(lambda:json.loads(gate.read_text())['mapper_allowed'])
            paddle(E.BTN_TRIGGER_HAPPY1,0)
            broker.terminate();broker.wait(timeout=5);time.sleep(2.2)
            before=fires();tap(E.BTN_MODE);time.sleep(.2);assert fires()==before
            print('PASS: raw evdev, old A+R1 disabled, ordered paddles cycle Game/OS/Pointer/Game, four OS bindings, exclusive pointer, expired lease')
        finally:
            for process in (mapper,broker):
                if process and process.poll() is None:
                    process.terminate();process.wait(timeout=8)
            reader.close();pad.close();paddles.close()
            if previous_runtime is None:os.environ.pop('XDG_RUNTIME_DIR',None)
            else:os.environ['XDG_RUNTIME_DIR']=previous_runtime


if __name__=='__main__':main()
