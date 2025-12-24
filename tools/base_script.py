import socket, time
ESP32_IP = '192.168.0.61'
UDP_PORT = 9999
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

def send(cmd):
    sock.sendto((cmd + '\n').encode(), (ESP32_IP, UDP_PORT))

print('Forward 50% for 3s')
send('F,50'); time.sleep(3)
print('Backward 70% for 5s')
send('B,70'); time.sleep(5)
print('Forward 50% for 3s')
send('F,50'); time.sleep(3)
print('Stop')
send('S')

sock.close()