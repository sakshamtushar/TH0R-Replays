#!/bin/sh
# Firewall for a dual-homed lab server's detonation-side interface.
# Usage: detonation-fw.sh logging|sim <iso-interface>    (idempotent, run as root)
set -eu
ROLE=$1
IF=$2
ip link show "$IF" >/dev/null
# Fail closed: refuse to run on the interface that carries the default route.
if ip route show default | grep -qw "dev $IF"; then
    echo "refusing: $IF carries the default route" >&2; exit 1
fi
UPLINK=$(ip route show default | awk '{for(i=1;i<NF;i++) if($i=="dev") print $(i+1)}' | head -1)

# DOCKER_PORTS: published bound to this host's own LAN IP (not 0.0.0.0), so they need a
# PREROUTING redirect to that IP, and the redirected traffic then takes the INPUT path, not
# FORWARD, once the destination becomes a local address. HOST_TCP/UDP: already reachable on
# every interface (bound 0.0.0.0) or served by this script itself (the sinkhole) — INPUT only.
# FWD_PORTS: published bound to 0.0.0.0, genuinely forwarded to a container via DOCKER-USER.
case $ROLE in
    logging) DOCKER_PORTS="9200 8220"; HOST_IP=$(ip -4 -o addr show "$UPLINK" | awk '{print $4}' | cut -d/ -f1)
             HOST_TCP=""; HOST_UDP=""; FWD_PORTS="" ;;
    sim)     DOCKER_PORTS=""; HOST_TCP="80 443 406 408 1488"; HOST_UDP="53"; FWD_PORTS="8888" ;;
    *) echo "role must be logging or sim" >&2; exit 1 ;;
esac

# Redirect host-IP-bound container ports from the detonation interface to this host's real IP.
iptables -t nat -N DET-DNAT 2>/dev/null || iptables -t nat -F DET-DNAT
for p in $DOCKER_PORTS; do
    iptables -t nat -A DET-DNAT -p tcp --dport "$p" -j DNAT --to-destination "$HOST_IP:$p"
done
iptables -t nat -C PREROUTING -i "$IF" -j DET-DNAT 2>/dev/null || iptables -t nat -I PREROUTING -i "$IF" -j DET-DNAT

# Traffic to this host itself (including the just-redirected DOCKER_PORTS, now local-destined)
iptables -N DET-IN 2>/dev/null || iptables -F DET-IN
iptables -A DET-IN -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A DET-IN -p icmp -j ACCEPT
for p in $HOST_TCP $DOCKER_PORTS; do iptables -A DET-IN -p tcp --dport "$p" -j ACCEPT; done
for p in $HOST_UDP; do iptables -A DET-IN -p udp --dport "$p" -j ACCEPT; done
iptables -A DET-IN -j DROP
iptables -C INPUT -i "$IF" -j DET-IN 2>/dev/null || iptables -I INPUT -i "$IF" -j DET-IN

# Forwarded traffic: only ports genuinely published to 0.0.0.0, never out of the uplink
iptables -N DET-FWD 2>/dev/null || iptables -F DET-FWD
iptables -A DET-FWD -o "$UPLINK" -j DROP
for p in $FWD_PORTS; do
    iptables -A DET-FWD -p tcp -m conntrack --ctorigdstport "$p" -j RETURN
done
iptables -A DET-FWD -j DROP
iptables -C DOCKER-USER -i "$IF" -j DET-FWD 2>/dev/null || iptables -I DOCKER-USER -i "$IF" -j DET-FWD

# No IPv6 on the detonation side
ip6tables -C INPUT -i "$IF" -j DROP 2>/dev/null || ip6tables -I INPUT -i "$IF" -j DROP
ip6tables -C FORWARD -i "$IF" -j DROP 2>/dev/null || ip6tables -I FORWARD -i "$IF" -j DROP
echo "detonation firewall applied: role=$ROLE iface=$IF uplink=$UPLINK"
