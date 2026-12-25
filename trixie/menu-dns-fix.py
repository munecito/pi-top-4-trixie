# The menu's "Cloudflare DNS" item writes /etc/resolv.conf.head and runs "resolvconf -u". Trixie has no resolvconf:
# NetworkManager writes /etc/resolv.conf. This makes the item add or remove a NetworkManager setting instead.
# While on, Cloudflare's servers replace the network's own, so names that only the local router knows stop working.
import sys
p = sys.argv[1] + "/usr/lib/python3/dist-packages/pt_miniscreen/actions.py"
s = open(p).read()
new = '''

# Trixie: these replace the functions above.
NM_CLOUDFLARE_DNS_FILE = "/etc/NetworkManager/conf.d/90-pt-miniscreen-cloudflare-dns.conf"


def cloudflare_dns_is_set():
    return "Enabled" if path.exists(NM_CLOUDFLARE_DNS_FILE) else "Disabled"


def add_cloudflare_dns():
    with open(NM_CLOUDFLARE_DNS_FILE, "w") as f:
        f.write(
            "[global-dns-domain-*]\\n"
            "servers=1.1.1.1,1.0.0.1,2606:4700:4700::1111,2606:4700:4700::1001\\n"
        )


def remove_cloudflare_dns():
    if path.exists(NM_CLOUDFLARE_DNS_FILE):
        remove(NM_CLOUDFLARE_DNS_FILE)


def update_resolvconf_configuration():
    run_command("nmcli general reload", timeout=10)
'''
assert "NM_CLOUDFLARE_DNS_FILE" not in s, "already applied"
for name in ("cloudflare_dns_is_set", "add_cloudflare_dns", "remove_cloudflare_dns", "update_resolvconf_configuration"):
    assert s.count(f"def {name}(") == 1, name
old = "from os import kill, path, system"
assert s.count(old) == 1, old
open(p, "w").write(s.replace(old, "from os import kill, path, remove, system") + new)
