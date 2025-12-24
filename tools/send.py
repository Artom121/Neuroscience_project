import socket, sys
if len(sys.argv) < 2:
    print('Usage: send.py "F,40"')
    sys.exit(1)
msg = sys.argv[1] + '\n'
ESP = ('192.168.0.61', 9999)
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.sendto(msg.encode('utf-8'), ESP)
print('sent', msg)