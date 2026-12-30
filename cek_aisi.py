import requests, re, aisi
r = requests.get("https://www.aisi.or.id/statistic/", headers=aisi.UA, timeout=60)
t = r.text
print("AISI", r.status_code, len(t), t.count("<table"), re.findall(r"Year\s+20\d\d", aisi._sel(t))[:10])
print("AISI T", aisi._sel(re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S))[:600])
for m in list(re.finditer(r"<table", t))[:3]:
    print("AISI pre", aisi._sel(t[max(0, m.start()-400):m.start()])[-150:])
h = aisi.ambil(); print("AISI hasil", {k: len(v[2]) for k, v in h.items()})
