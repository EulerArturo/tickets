# Manual de Despliegue ITSM en Oracle Cloud (OCI)

## 1. Crear cuenta en Oracle Cloud
- Ir a https://www.oracle.com/cloud/free/
- Clic en **Start for free**.
- Completar formulario (nombre, email, país).
- Verificar correo y activar cuenta.
- Ingresar tarjeta para validación (no se cobra en Free Tier).
- Crear el **Tenant** (nombre de organización).
- Acceder a la consola: https://cloud.oracle.com/

---

## 2. Crear una instancia (VM) Ubuntu en OCI

1. En la consola, ir a **Compute → Instances**.
2. Clic en **Create Instance**.
3. Nombre: `itsm-prod` (o el que prefieras).
4. **Image**: Cambiar a **Ubuntu 22.04** o **24.04** (no Oracle Linux).
5. **Shape**: Seleccionar **Ampere (A1)** y elegir `VM.Standard.A1.Flex` (Always Free).
   - OCPU: 1, RAM: 6 GB (o el máximo permitido).
6. **Networking**:
   - Crear nueva VCN y nueva subred pública.
   - Activar **Automatically assign public IPv4 address**.
7. **SSH Keys**:
   - Seleccionar **Generate a key pair for me**.
   - Descargar y guardar la llave privada.
8. Dejar opciones avanzadas y almacenamiento por defecto.
9. Clic en **Create**.

---

## 3. Asignar IP pública si no aparece automáticamente

- Ir a la pestaña **Networking** de la instancia.
- Clic en el nombre del **Primary VNIC**.
- Ir a **IP administration**.
- Clic en los tres puntos (···) → **Edit**.
- Seleccionar **Ephemeral public IP** y guardar.
- Copiar la IP pública asignada.

---

## 4. Conectarse por SSH a la VM

- Desde Windows, abrir PowerShell.
- Usar el comando (ajusta la ruta a tu llave):
```powershell
ssh -i C:\Users\juancarlos\Downloads\ssh-key-2026-03-06.key ubuntu@<IP_PUBLICA>
```
- Si pregunta por “yes/no” de autenticidad, escribe `yes`.

---

## 5. (A partir de aquí, ya dentro de la VM Ubuntu)

- Actualizar sistema:
```bash
sudo apt update
sudo apt upgrade -y
```
- Instalar dependencias base:
```bash
sudo apt install -y python3-venv python3-pip nginx postgresql postgresql-contrib git
```
- Validar versiones:
```bash
python3 --version
nginx -v
psql --version
```

---

## 6. Subir el proyecto a la VM

- Opción A: Clonar desde GitHub:
```bash
git clone <URL_REPO> /var/www/itsm
```
- Opción B: Subir por SCP:
```powershell
scp -i C:\Users\juancarlos\Downloads\ssh-key-2026-03-06.key -r C:\ruta\proyecto ubuntu@<IP_PUBLICA>:/var/www/itsm
```
- Dar permisos:
```bash
sudo chown -R ubuntu:ubuntu /var/www/itsm
```

---

## 7. Configurar entorno Python y dependencias

```bash
cd /var/www/itsm
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r deployment/requirements.txt
```

---

## 8. Configurar variables de entorno

```bash
cp deployment/.env.example .env
nano .env
```
- Cambiar valores reales: SECRET_KEY, DB, SMTP, ALLOWED_HOSTS, etc.

---

## 9. Crear base de datos y usuario PostgreSQL

```bash
sudo -u postgres psql -c "CREATE DATABASE itsm;"
sudo -u postgres psql -c "CREATE USER itsm WITH PASSWORD '<password_fuerte>';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE itsm TO itsm;"
```

---

## 10. Migraciones y archivos estáticos

```bash
source .venv/bin/activate
python manage.py migrate
python manage.py collectstatic --noinput
```

---

## 11. Crear superusuario y grupos

```bash
python manage.py createsuperuser
python manage.py shell
```
En shell:
```python
from django.contrib.auth.models import Group
Group.objects.get_or_create(name="Staff_Tecnico")
Group.objects.get_or_create(name="Coordinadores")
exit()
```

---

## 12. Configurar Gunicorn y Nginx

- Copiar y editar archivos de deployment (`itsm.service`, `nginx.conf`).
- Habilitar y arrancar servicios:
```bash
sudo cp deployment/itsm.service /etc/systemd/system/itsm.service
sudo systemctl daemon-reload
sudo systemctl enable itsm
sudo systemctl start itsm

sudo cp deployment/nginx.conf /etc/nginx/sites-available/itsm
sudo ln -sf /etc/nginx/sites-available/itsm /etc/nginx/sites-enabled/itsm
sudo nginx -t
sudo systemctl restart nginx
```

---

## 13. Validar acceso

- Navegar a `http://<IP_PUBLICA>/` y `/admin/`
- Probar login, creación de tickets, roles, dashboard, etc.

---

¿Dudas? Revisa la documentación de Oracle Cloud o pide ayuda aquí.