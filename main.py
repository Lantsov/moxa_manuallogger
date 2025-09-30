#!/usr/bin/python
import requests
from base64 import b64encode
import urllib3
import time
import json
import csv
import sys
import os
import sh
from datetime import datetime
from libmxidaf_py import Modbus, Tag, Time, Value, TagV2
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
token = str(sys.argv[1])
protocol = str(sys.argv[2])
remoteserver = str(sys.argv[3])
port = str(sys.argv[4])
upload_dir = str(sys.argv[5])
#remoteserver = protocol + '://' + remoteserver + ':' + port + '/' + upload_dir
remoteserver = protocol + '://' + remoteserver + '/' + upload_dir
print(remoteserver)
print('poll: '+str(sys.argv[6]))
freq_poll = int(sys.argv[6])
freq_pub = int(sys.argv[7]) * 60 # mins to seconds
print('pub:'+str(freq_pub))
auth = str(sys.argv[8]) + ':' + str(sys.argv[9]) # login:pass
auth = b64encode(auth).decode("ascii")
header_get = {'mx-api-token':token,'Connection':'Close','Keep-Alive':'timeout=1,max=10'}
print(str(auth))
if str(auth) != 'Og==':
    header_post = {'Autorization':'Basic %s' % auth,'Connection':'Close','Keep-Alive':'timeout=1,max=10'}
else:
    header_post = {'Connection':'Close','Keep-Alive':'timeout=1,max=10'}
rec = int(freq_pub) // int(freq_poll)
print('rec: '+str(rec))
device = list()
temp_device = list()
url = list()
title = list()
_temp_ = None
iteration = 0
conn_stat = False
movefrom = str()
moveto = str()
before = float()
def save(filename,content):
    if os.path.exists(filename):
        with open(filename, 'a') as file:
            file.writelines(content)
    else:
        with open(filename, 'wt') as file:
            file.write(content)
def move(filename,movefrom='/usr/local/bin/records/',moveto='/usr/local/bin/tosend/'):
    movefrom = str(movefrom) + str(filename)
    print('from: '+movefrom)
    moveto = str(moveto) +  str(filename)
    print('to: '+moveto)
    if os.path.exists(movefrom):
        os.rename(movefrom, moveto)
    else:
        pass
def check(path='/usr/local/bin/tosend'):
    return list(os.listdir(path))
def filename(GW,device):
    return GW + '_MOXA_' + device + '_' + str(datetime.now().strftime('%Y%m%d-%H%M')) + '.csv'
def setCCS(status):
    data = {
        "code": 200,
        "method": "put",
        "resource": "/CCS/schneider",
        "data": {
        }
    }
    data["data"]["status"] = status
    sh.mosquitto_pub("-t", "/controller", "-m", json.dumps(data, indent=2))
def send(filename,path='/usr/local/bin/tosend/',serv=remoteserver,delete=True,doMove=False,movepath='/usr/local/bin/_send/'):
    with open(path + filename, 'r') as readfile:
        content = readfile.read()
        print(content)
    files = {'file': (filename, content)}
    print(header_post)
    try:
        req = requests.post(serv, files=files, headers=header_post)
        print(req.status_code)
        if req.status_code == 200:
            setCCS('True')
            if remove:
                os.remove(path + filename)
            elif doMove:
                move(filename,path,movepath)
        else:
            setCCS('False')
    except:
        print('except')
        move(filename,path)
def timeline(freq_poll):
    if freq_poll >= 60:
        output = str(datetime.now().strftime('%Y-%m-%d %H:%M:00'))
    else:
        output = str(datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    return output

# test connection
#r = requests.get(str(protocol)+'://'+str(sys.argv[3]))
#if r.status_code == '200':
#    setCCS('True')
#else:
#    setCCS('False')
setCCS('True')
GW_ip = ''
GW_mac = ''
GW_info = requests.get('https://localhost/api/v1/system/status', verify=False, headers=header_get)
GW_info = json.loads(GW_info.text)
GW_name = str(GW_info['hostname'])
GW_info = requests.get('https://localhost/api/v1/network/ethernets', verify=False, headers=header_get)
GW_info = json.loads(GW_info.text)
print(len(GW_info))
if len(GW_info) > 1:
    for a in range(0,len(GW_info)):
        if str(GW_info[a]['status']) == 'true':
            GW_ip = str(GW_info[a]['ip'])
            GW_mac = str(GW_info[a]['mac'])
            break
        else:
            continue
else:
    GW_ip = str(GW_info['ip'])
    GW_mac = str(GW_info['mac'])
del GW_info
device_info = requests.get('https://localhost/api/v1/mxc/modbus/equipments', verify=False, headers=header_get)
device_info = json.loads(device_info.text)
DEVICE_number = len(device_info)
print(DEVICE_number)
for b in range(0,DEVICE_number):
    _temp_ = list()
    _temp_ += [device_info[b]['equipmentName']]
    _temp_ += [len(device_info[b]['equipmentTags'])]
    for c in range(0,len(device_info[b]['equipmentTags'])):
        if device_info[b]['equipmentTags'][c]['name'] == 'ActiveEnergy':
            _temp_ += 'Active Energy delivered (Wh)'
        else:
            _temp_ += [device_info[b]['equipmentTags'][c]['name']]
    print(_temp_)
    device += [_temp_]
del device_info
_temp_ = None
for d in range(0,DEVICE_number):
    _temp_ = 'https://localhost/api/v1/mxc/modbus/access/' + device[d][0] + '/'
    url.append(_temp_)
    _temp_ = 'Gateway Name,Gateway IP Address,Gateway MAC Address,Device Name,Logging Interval,Records\n'
    _temp_ += GW_name + ',' + GW_ip + ',' + GW_mac + ',' + device[d][0] + ',' + str(freq_poll) + 's,' + str(rec) + '\n\n'
    _temp_ += 'Local Time Stamp'
    for e in range(0,device[d][1]):
        _temp_ += ',' + device[d][2+e]
    _temp_ += '\n'
    title.append(_temp_)
_temp_ = None
print('check: '+str(len(check('/usr/local/bin/records'))))
while len(check('/usr/local/bin/records')) > 0:
    move(check('/usr/local/bin/records')[0],'/usr/local/bin/records/','/usr/local/bin/tosend/')
TIME_start_min = int(time.strftime('%M', time.localtime()))
TIME_start_sec = int(time.strftime('%S', time.localtime()))
TIME_start_full = TIME_start_min * 60 + TIME_start_sec
timeToPub = (((TIME_start_full // freq_pub) + 1) * freq_pub) - TIME_start_full
timeToPoll = (((TIME_start_full // freq_poll) + 1) * freq_poll) - TIME_start_full
if timeToPub <= timeToPoll:
    rec_first = rec
    before = timeToPub
else:
    rec_first = timeToPub // freq_poll
    before = timeToPoll
if before >= 10:
    for d in range(0,len(check())):
        send(check()[0],'/usr/local/bin/tosend/')
        if before < 2:
            break
print(before)
print('REC_F: '+str(rec_first))
time.sleep(before)
while True:
    print('START')
    files = None
    files = list()
    iteration += 1
    if iteration == 1:
        REC_F = rec_first
    else:
        REC_F = rec
    for e in range(0,DEVICE_number):
        print('device: '+device[e][0])
        files.append(filename(GW_name,device[e][0]))
        save('/usr/local/bin/records/' + str(files[e]),title[e])
    for f in range(0,REC_F):
        TIME_start = int(time.time())
        for h in range(0,DEVICE_number):
            _temp_ = timeline(freq_poll)
            for i in range(0,device[e][1]):
                modbus = Modbus.instance()
                tag = modbus.read(str(device[e][0]), str(device[e][2+i]))
                value = str(tag.value())
                print('value: '+value)
                _temp_ += ',' + value
            _temp_ += '\n'
            save('/usr/local/bin/records/' + files[h],_temp_)
        wfv = float(freq_poll - (int(time.time()) - TIME_start))
        print(wfv)
        time.sleep(wfv)
    for g in range(0,DEVICE_number):
        send(files[g],'/usr/local/bin/records/')
