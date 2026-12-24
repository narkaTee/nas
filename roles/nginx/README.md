# nginx HTTPS reverse proxy

Configure one or more HTTPS sites on Debian. Each site forwards every path to
one upstream without rewriting the URI. Supply certificates before applying
the role. It does not configure DNS, issue certificates, or open firewall ports.

```yaml
nginx_start_after:
  - wg-quick@wg0.service
nginx_sites:
  - server_name: pi-roam.example.org
    listen_address: 10.77.0.2
    upstream: http://127.0.0.1:8799
    certificate: /etc/letsencrypt/live/pi-roam.example.org/fullchain.pem
    certificate_key: /etc/letsencrypt/live/pi-roam.example.org/privkey.pem
    websockets: true
    proxy_buffering: false
    proxy_read_timeout: 300
    client_max_body_size: 32m
```

The port defaults to 443. Use brackets around IPv6 listen addresses. The role
disables Debian's default HTTP site unless `nginx_disable_default_site` is false.
For WireGuard-only access, also restrict the HTTPS port in the host firewall.
