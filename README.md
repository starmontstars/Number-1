# Number-1
A basic desktop terminal connection application.

## What this is
This is a minimal prototype for sharing a desktop screen from one machine (host)
so another machine (client) can view it. It is **not** a full TeamViewer replacement and
has no authentication or encryption, so only use it on trusted networks.

## Requirements
- Python 3.10+
- Windows, macOS, or Linux (host uses screen capture)

Install dependencies:
```bash
pip install -r app/requirements.txt
```

## Run the host (machine to be shared)
```bash
python app/host.py --host 0.0.0.0 --port 5901 --fps 8
```

## Run the client (viewer)
```bash
python app/client.py <HOST_IP> --port 5901
```

## Run across separate networks (relay mode)
1. Run the relay on a publicly reachable server:
```bash
python app/relay.py --host 0.0.0.0 --port 7000
```

2. Start the host, pointing at the relay and a shared session id:
```bash
python app/host.py --relay <RELAY_IP> --relay-port 7000 --session demo
```

3. Start the client with the same relay + session id:
```bash
python app/client.py any --relay <RELAY_IP> --relay-port 7000 --session demo
```

## Notes / limitations
- Relay mode requires a publicly reachable server you control.
- No encryption, authentication, or compression tuning.
- View-only (no mouse/keyboard control yet).

If you want keyboard/mouse control, TLS, relay servers, or NAT traversal, those can be
added next.
