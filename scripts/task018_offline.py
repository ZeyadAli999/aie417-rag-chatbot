"""Run the actual web application with a loopback-only Python socket policy."""

import argparse
from ipaddress import ip_address
from pathlib import Path
import socket
import sys


def local(host):
    if host in (None, 'localhost', b'localhost'):
        return True
    try:
        return ip_address(host.decode() if isinstance(host, bytes) else host).is_loopback
    except ValueError:
        return False


def install_guard():
    def deny_external(event, args):
        host = None
        if event == 'socket.connect' and isinstance(args[1], tuple):
            host = args[1][0]
        elif event in {'socket.getaddrinfo', 'socket.gethostbyname', 'socket.gethostbyaddr'}:
            host = args[0]
        if not local(host):
            raise PermissionError(f'Offline verification blocked {event} for {host}')

    sys.addaudithook(deny_external)
    try:
        socket.getaddrinfo('labfix-offline-probe.invalid', 443)
    except PermissionError:
        print('Offline check: external DNS rejected before resolution', flush=True)
    else:
        raise RuntimeError('The loopback guard did not block the negative control.')


def main():
    import os

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8502)
    parser.add_argument('--db', type=Path, required=True)
    args = parser.parse_args()
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['LABFIX_EVAL_RAW'] = '1'
    os.environ['LABFIX_WEB_DB'] = str(args.db.resolve())
    for key, value in {'OMP_NUM_THREADS': '6', 'MKL_NUM_THREADS': '6',
                       'LABFIX_GPU_LAYERS': '24', 'LABFIX_LLAMA_DEVICE': 'Vulkan0'}.items():
        os.environ.setdefault(key, value)
    install_guard()
    import uvicorn

    uvicorn.run('labfix.web_api:app', host='127.0.0.1', port=args.port, access_log=False)


if __name__ == '__main__':
    main()
