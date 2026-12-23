# Configuración de Cloudflare: Smart Fuel Monitoring

## Arquitectura

```
Demo HTML (Cloudflare Workers, workers.dev)
   └─ botón → https://<subdominio>.trycloudflare.com/metabase/dashboard/3
        └─ cloudflared (quick tunnel, en la EC2)
             └─ Nginx (127.0.0.1:8080)
                  └─ Metabase (127.0.0.1:3000)
```

Nginx escucha solo en `127.0.0.1`, así que el puerto 8080 no queda expuesto directamente a internet.

## Túnel: servicio systemd

Archivo: `/etc/systemd/system/cf-quick.service`

```ini
[Unit]
Description=Cloudflare quick tunnel
After=network-online.target nginx.service
Wants=network-online.target

[Service]
User=ubuntu
ExecStart=/usr/bin/cloudflared tunnel --no-autoupdate --url http://localhost:8080
Restart=always
RestartSec=20

[Install]
WantedBy=multi-user.target
```

`Restart=always` vuelve a levantar el túnel 20 segundos después de una caída.

## Nginx

Archivo: `/etc/nginx/sites-enabled/demo`

```nginx
server {
    listen 127.0.0.1:8080;

    # El botón del HTML apunta acá: redirige al link público de Metabase
    location = /metabase/dashboard/3 {
        return 302 /public/dashboard/278a972d-269b-4eeb-a978-4eb1c049f402;
    }

    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;
        proxy_read_timeout 300s;
        proxy_buffering off;
    }
}
```

## Operación

```bash
# Estado del túnel
systemctl status cf-quick

# URL pública actual (la más reciente es la válida)
journalctl -u cf-quick | grep trycloudflare.com | tail -n 1

# Validar y recargar Nginx
sudo nginx -t && sudo systemctl reload nginx
```

## Limitaciones

- La URL de `trycloudflare.com` cambia cada vez que se reinicia el servicio. Si cambia, hay que actualizar el botón de la demo.
- El quick tunnel está pensado para pruebas y demos, no para producción.
- El túnel publica todo Metabase (incluido el login), no solo el dashboard.
