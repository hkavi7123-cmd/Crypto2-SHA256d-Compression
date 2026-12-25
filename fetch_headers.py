import urllib.request
import json
import struct
import binascii
import hashlib

blocks = [0, 1, 170, 1000, 10000]
headers = []
for b in blocks:
    url = f"https://blockchain.info/rawblock/{b}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    data = json.loads(urllib.request.urlopen(req).read().decode())
    ver = struct.pack("<I", data["ver"])
    prev = binascii.unhexlify(data.get("prev_block", "0"*64))[::-1]
    mrkl = binascii.unhexlify(data["mrkl_root"])[::-1]
    time = struct.pack("<I", data["time"])
    bits = struct.pack("<I", data["bits"])
    nonce = struct.pack("<I", data["nonce"])
    hdr = ver + prev + mrkl + time + bits + nonce
    assert len(hdr) == 80
    h_d = hashlib.sha256(hashlib.sha256(hdr).digest()).digest()[::-1]
    h_d_hex = binascii.hexlify(h_d).decode()
    assert h_d_hex == data["hash"], f"Mismatch for block {b}: {h_d_hex} vs {data['hash']}"
    hdr_hex = binascii.hexlify(hdr).decode()
    headers.append(hdr_hex)
    print(f"Block {b}: hash={data['hash']} nonce={data['nonce']} bits={hex(data['bits'])}")

with open("real_headers.txt", "w") as f:
    for h in headers:
        f.write(h + "\n")
print("Saved 5 verified real headers to real_headers.txt")
