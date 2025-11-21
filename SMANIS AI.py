# Robot Informasi SMA Negeri Ploso
# ESP32 Web Server + Servo + LED
# Versi MicroPython

import network
import socket
import time
from machine import Pin, PWM

# ==============================
# WI-FI ACCESS POINT
# ==============================
ssid = "SMA_PLOSO_AI"
password = "12345678"

ap = network.WLAN(network.AP_IF)
ap.active(True)
ap.config(essid=ssid, password=password)
print("AP IP:", ap.ifconfig()[0])

# ==============================
# SERVO + LED
# ==============================
led = Pin(2, Pin.OUT)
servo = PWM(Pin(12), freq=50)

servoAktif = False
sudut = 90

def servo_write(angle):
    duty = int((angle / 180 * 2 + 0.5) / 20 * 1023)
    servo.duty(duty)

servo_write(90)

def servoGoyangKecil():
    global sudut
    if not servoAktif:
        return
    sudut += 3 if sudut < 110 else -3
    if sudut < 70:
        sudut = 70
    if sudut > 110:
        sudut = 110
    servo_write(sudut)
    led.value(1 if sudut % 10 < 5 else 0)

# ==============================
# HTML PAGE
# ==============================

html = """<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI SMA Negeri Ploso</title>
<style>
body{font-family:Arial;text-align:center;background:#f2f2f2;}
button{padding:15px 25px;margin:10px;font-size:18px;border:none;
background:#4CAF50;color:white;border-radius:10px;}
button.stop{background:#e53935;}
#status{margin-top:20px;font-size:20px;color:#333;}
</style>
</head>
<body>
<h2>Robot AI SMA Negeri Ploso</h2>
<p id="status">Sistem siap dijalankan...</p>
<button id="mulai">Mulai Mendengar</button>
<button id="stop" class="stop">Hentikan Bicara</button>

<script>
let synth = window.speechSynthesis;
let recognition;
let sedangBicara = false;
let sedangMendengar = false;
let sudahSapa = false;

function bicara(teks){
  sedangBicara = true;
  if (recognition) recognition.abort();
  fetch('/bicaraMulai');
  let ucapan = new SpeechSynthesisUtterance(teks);
  ucapan.lang = 'id-ID';
  document.getElementById('status').innerText = 'Bicara: ' + teks;
  synth.cancel();
  synth.speak(ucapan);
  ucapan.onend = () => {
    sedangBicara = false;
    fetch('/bicaraSelesai');
    document.getElementById('status').innerText = 'Selesai menjawab. Tekan tombol untuk bertanya.';
  };
}

function mulaiDengar(){
  if (sedangBicara || sedangMendengar) return;

  if (!sudahSapa) {
    sudahSapa = true;
    bicara('Saya AI SMANIS. Apa ada yang bisa saya bantu seputar SMA Negeri Ploso?');
    setTimeout(() => { mulaiDengar(); }, 7000);
    return;
  }

  if(!('webkitSpeechRecognition' in window)){
    alert('Browser tidak mendukung pengenalan suara');
    return;
  }

  sedangMendengar = true;
  recognition = new webkitSpeechRecognition();
  recognition.lang = 'id-ID';
  recognition.continuous = false;
  recognition.interimResults = true;

  document.getElementById('status').innerText = 'Mendengarkan...';
  recognition.start();

  recognition.onresult = function(event){
    let hasil = '';
    for(let i = event.resultIndex; i < event.results.length; ++i){
      hasil += event.results[i][0].transcript;
    }
    document.getElementById('status').innerText = 'Kamu berkata: ' + hasil;

    if(event.results[0].isFinal){
      sedangMendengar = false;
      proses(hasil.toLowerCase().trim());
    }
  };

  recognition.onerror = function(){
    sedangMendengar = false;
    document.getElementById('status').innerText = 'Kesalahan mendengar. Tekan tombol lagi.';
  };
};

function proses(teks){
  let jawaban = '';

  if(teks.includes('kepala sekolah')) jawaban = 'Kepala sekolah SMA Negeri Ploso adalah Ibu Qoidatun Nisak, S.Pd, M.Pd.';
  else if(teks.includes('fasilitas')) jawaban = 'SMA Negeri Ploso memiliki laboratorium komputer, bahasa, perpustakaan, dan lapangan olahraga.';
  else if(teks.includes('ekstrakurikuler')) jawaban = 'Ada pramuka, paskibra, PMR, futsal, taekwondo, Rohis, dan voli.';
  else if(teks.includes('prestasi')) jawaban = 'SMA Negeri Ploso berprestasi di bidang bola voli tingkat kabupaten juara pertama.';
  else if(teks.includes('visi')) jawaban = 'Visi SMA Negeri Ploso adalah berimtaq, berprestasi, tertib, santun dan disiplin adalah jiwaku.';
  else if(teks.includes('misi')) jawaban = 'Misi SMA Negeri Ploso adalah meningkatkan keimanan, prestasi akademik, dan membentuk budaya sekolah tertib, santun, dan disiplin.';
  else if(teks.includes('ruang tu')) jawaban = 'Dari gerbang timur, belok kiri tiga puluh meter, ada pintu bertuliskan ruang TU.';
  else if(teks.includes('terima kasih')) { bicara('Terima kasih, sampai jumpa.'); return; }
  else jawaban = 'Maaf, bisa diulangi pertanyaannya seputar SMA Negeri Ploso?';

  fetch('/led');
  bicara(jawaban);
}

document.getElementById('mulai').onclick = ()=>{ mulaiDengar(); };
document.getElementById('stop').onclick = ()=>{
  synth.cancel();
  sedangBicara = false;
  fetch('/bicaraSelesai');
  document.getElementById('status').innerText = 'Bicara dihentikan.';
};
</script>
</body>
</html>
"""

# ==============================
# WEB SERVER
# ==============================

def start_server():
    addr = socket.getaddrinfo("0.0.0.0", 80)[0][-1]
    s = socket.socket()
    s.bind(addr)
    s.listen(5)
    print("Web server siap.")

    global servoAktif

    while True:
        try:
            conn, addr = s.accept()
            request = conn.recv(1024).decode()

            if "GET /bicaraMulai" in request:
                servoAktif = True
                conn.send(b"HTTP/1.1 200 OK\r\n\r\nok")

            elif "GET /bicaraSelesai" in request:
                servoAktif = False
                servo_write(90)
                led.value(0)
                conn.send(b"HTTP/1.1 200 OK\r\n\r\nok")

            elif "GET /led" in request:
                for i in range(3):
                    led.value(1)
                    time.sleep(0.15)
                    led.value(0)
                    time.sleep(0.15)
                conn.send(b"HTTP/1.1 200 OK\r\n\r\nok")

            else:
                conn.send("HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n" + html)

            conn.close()
        except:
            pass
        
        if servoAktif:
            servoGoyangKecil()
            time.sleep(0.08)

# Jalankan server
start_server()
