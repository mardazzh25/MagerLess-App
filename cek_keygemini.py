                   
                                                                    
                                                           
import os
import json
import urllib.request
import urllib.error


def baca_dari_env(nama_file, nama_variabel):
                                                    
    isi = ""
    if os.path.exists(nama_file):
        with open(nama_file, "r", encoding="utf-8") as file:
            for baris in file:
                baris = baris.strip()
                if baris.startswith(nama_variabel + "="):
                    bagian = baris.split("=", 1)                         
                    isi = bagian[1].strip().strip('"').strip("'")
    return isi


key = baca_dari_env(".env", "GEMINI_API_KEY")
model = baca_dari_env(".env", "GEMINI_MODEL")

if key == "":
    print("GEMINI_API_KEY tidak ditemukan di .env")
elif model == "":
    print("GEMINI_MODEL tidak ditemukan di .env")
else:
    print("Key dicek  : " + key[:6] + "...")
    print("Model dicek: " + model)

    alamat = ("https://generativelanguage.googleapis.com/v1beta/models/"
              + model + ":generateContent")

                                              
    data = {"contents": [{"parts": [{"text": "Jawab dengan satu kata: OK"}]}]}
                                                         
                                                                                         
    isi_kirim = json.dumps(data).encode("utf-8")

    permintaan = urllib.request.Request(alamat, data=isi_kirim, method="POST")
    permintaan.add_header("Content-Type", "application/json")
    permintaan.add_header("x-goog-api-key", key)

    try:
        respon = urllib.request.urlopen(permintaan, timeout=30)
        print("HASIL: BERHASIL (kode " + str(respon.status) + ")")
        print("Key dan model sudah benar. Quiz & flashcard AI seharusnya jalan.")
    except urllib.error.HTTPError as e:
        print("HASIL: GAGAL (kode " + str(e.code) + ")")
                                                          
        pesan = e.read().decode("utf-8")
        print("Pesan dari Google:")
        print(pesan)
    except urllib.error.URLError:
        print("HASIL: tidak bisa terhubung. Cek koneksi internet.")