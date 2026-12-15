"""The network guard (moved here from app_gui in GR1 so Stationkeeper Review shares it): imported first, it replaces
socket.connect and getaddrinfo with a refusal for anything but this PC (loopback), and urlopen and urlretrieve with a
refusal. Stationkeeper (app_gui), Stationkeeper Training and Stationkeeper Review all install it at start. House rule 1;
tests/test_house_rules.py allows this file, and only this file, to import socket and urllib.request."""
import socket
import urllib.request

LOOPBACK = {"127.0.0.1", "::1", "localhost"}
_real_connect = socket.socket.connect
_real_getaddrinfo = socket.getaddrinfo


def guarded_connect(self, address, *args, **kwargs):
    if isinstance(address, tuple) and address and address[0] not in LOOPBACK:
        raise OSError("Offline Lockdown Active: outbound network connections are disabled.")
    return _real_connect(self, address, *args, **kwargs)


def guarded_getaddrinfo(host, *args, **kwargs):
    if host not in (None, "", *LOOPBACK):
        raise OSError("Offline Lockdown Active: DNS lookups are disabled.")
    return _real_getaddrinfo(host, *args, **kwargs)


def blocked_network(*args, **kwargs):
    raise RuntimeError("Offline Lockdown Active: Outbound network connections are disabled.")


def install():
    socket.socket.connect = guarded_connect
    socket.getaddrinfo = guarded_getaddrinfo
    urllib.request.urlopen = blocked_network
    urllib.request.urlretrieve = blocked_network


install()
