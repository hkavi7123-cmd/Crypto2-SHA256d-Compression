with open("sha256_scanner.c.bak", "r", encoding="utf-8") as f:
    code = f.read()

# 1. We start from sha256_scanner.c.bak (clean baseline before Tasks 1-5 experimental variants)
# Let's inspect what was in sha256_scanner.c.bak
print("Loaded sha256_scanner.c.bak, length:", len(code))
