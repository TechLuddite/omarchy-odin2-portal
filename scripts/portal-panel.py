#!/usr/bin/env python3
"""Inspect/watch Portal QML over the existing SSH connection, without screenshots.

Hardware inspection exports only the hardware panel's bounded visual subtree.
Status inspection reads the odin-ui plugin's status endpoint: open views, their
sizes and theme values. Navigation changes only the named panel's UI; hardware writes remain
separate explicit controls. No additional listener or desktop package is needed.
"""
import argparse
import json
import math
import os
import shlex
import subprocess
import sys

REMOTE = r'''
import json,os,subprocess,sys,time
request=json.load(sys.stdin)
for line in subprocess.check_output(['systemctl','--user','show-environment'],text=True).splitlines():
    key,_,value=line.partition('=')
    if key in {'OMARCHY_PATH','XDG_RUNTIME_DIR','WAYLAND_DISPLAY','HYPRLAND_INSTANCE_SIGNATURE'}:os.environ[key]=value
os.environ.setdefault('OMARCHY_PATH','/usr/share/omarchy');os.environ['LANG']='C.UTF-8'
failures=0;previous=None;count=0
while True:
    try:
        result=subprocess.run(['omarchy-shell',request['target'],request['method']]+request['args'],
            text=True,capture_output=True,timeout=6,check=True)
        if len(result.stdout)>262144:raise ValueError('Inspection response exceeded 256 KiB')
        value=json.loads(result.stdout)
        if not isinstance(value,dict):raise ValueError('Expected a JSON object')
        failures=0
    except (subprocess.SubprocessError,ValueError) as error:
        failures+=1;value={'bridge_error':str(error),'stale':True}
    encoded=json.dumps(value,allow_nan=False,separators=(',',':'))
    if encoded!=previous or not request['changes_only']:
        print(encoded,flush=True);previous=encoded
    count+=1
    if failures>=3:sys.exit(1)
    if not request['watch'] or (request['count'] and count>=request['count']):
        sys.exit(1 if failures or value.get('error') else 0)
    time.sleep(request['interval'])
'''


def request_for(args):
    target = 'odin2-portal-hardware' if args.panel == 'hardware' else 'odin-native'
    request = dict(target=target, method='inspect' if args.panel == 'hardware' else 'status', args=[],
                   watch=args.command == 'watch', count=args.count, interval=args.interval, changes_only=args.changes_only)
    if args.command not in {'inspect', 'watch'}:
        if args.panel != 'hardware':
            raise ValueError('Navigation is currently available for the hardware panel only')
        action = {'op': args.command}
        if args.command in {'tab', 'section', 'scroll'}:
            if args.value is None:
                raise ValueError('This navigation command needs a value')
            action['value'] = float(args.value) if args.command == 'scroll' else args.value
            allowed = {'tab': {'overview', 'controls', 'clocks', 'sensors'}, 'section': {'power', 'fan', 'lights'}}
            if args.command in allowed and action['value'] not in allowed[args.command]:
                raise ValueError('Unknown tab or section')
            if args.command == 'scroll' and not math.isfinite(action['value']):
                raise ValueError('Scroll position must be finite')
        elif args.value is not None:
            raise ValueError('Open/close takes no value')
        request.update(method='navigate', args=[json.dumps(action, allow_nan=False)])
    return request


def summary(value, panel):
    if value.get('bridge_error'):
        return 'STALE: ' + value['bridge_error']
    if panel == 'status':
        sizes = value.get('sizes') or {}
        views = ', '.join(f"{name} {sizes[name].get('width')}x{sizes[name].get('height')}" if name in sizes else name
                          for name in value.get('views') or [])
        return f"odin-ui views=[{views}] area={value.get('width')}x{value.get('height')}"
    if 'scene' not in value:
        return json.dumps(value, ensure_ascii=False)
    state = f"hardware open={value.get('open')} tab={value.get('tab')} section={value.get('section')} stale={value.get('stale')}"
    lines = [state]
    nodes = value['scene'].get('nodes', [])
    by_path = {node['path']: node for node in nodes if node.get('path')}
    for node in nodes:
        parent = by_path.get(node.get('parent'))
        repeated = False
        visited = set()
        while parent and parent.get('path') not in visited:
            visited.add(parent.get('path'))
            if parent.get('text') == node.get('text'):
                repeated = True
                break
            parent = by_path.get(parent.get('parent'))
        if node.get('in_view') and node.get('text') and not repeated:
            b = node['bounds']
            lines.append(f"  [{b['x']},{b['y']} {b['width']}x{b['height']}] {node['text']}")
    if value['scene'].get('truncated'):
        lines.append('  [scene limit reached]')
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--panel', choices=['hardware', 'status'], default='hardware')
    parser.add_argument('--host', default=os.environ.get('ODIN2_PORTAL_HOST', 'odin2'),
                        help='Existing, trusted SSH alias (default: $ODIN2_PORTAL_HOST, else odin2)')
    parser.add_argument('--json', action='store_true', help='Print complete JSON; watch emits JSON Lines')
    parser.add_argument('--interval', type=float, default=1)
    parser.add_argument('--count', type=int, default=0, help='Watch samples, zero means until Ctrl+C')
    parser.add_argument('--changes-only', action='store_true')
    parser.add_argument('command', choices=['inspect', 'watch', 'open', 'close', 'tab', 'section', 'scroll'])
    parser.add_argument('value', nargs='?')
    args = parser.parse_args()
    if not 0.5 <= args.interval <= 60 or args.count < 0 or args.host.startswith('-'):
        parser.error('Use an interval from 0.5 to 60 seconds, a nonnegative count and an SSH host alias')
    try:
        request = request_for(args)
    except ValueError as error:
        parser.error(str(error))
    process = subprocess.Popen(['ssh', '-o', 'BatchMode=yes', args.host, 'python3', '-u', '-c', shlex.quote(REMOTE)],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        process.stdin.write(json.dumps(request, allow_nan=False))
        process.stdin.close()
        for line in process.stdout:
            if len(line) > 262144:
                raise ValueError('Bridge response exceeded 256 KiB')
            value = json.loads(line)
            print(json.dumps(value, ensure_ascii=False) if args.json else summary(value, args.panel), flush=True)
        return process.wait()
    except KeyboardInterrupt:
        return 130
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == '__main__':
    raise SystemExit(main())
