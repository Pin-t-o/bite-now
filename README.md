# BITE-NOW

Proyecto Flask + SQLite + HTML/CSS/JS puro basado en los criterios de aceptación de Jira.

## Funcionalidades incluidas

- Registro público solo para consumidores.
- Validación frontend y backend de campos obligatorios, edad, email y contraseña segura.
- Login con JWT, expiración, bloqueo por 5 intentos fallidos durante 15 minutos y mensajes genéricos.
- Redirección por rol: consumidor, restaurante y admin.
- Recuperación de contraseña con token de un solo uso y expiración. En modo demo, el enlace aparece en consola y también en la respuesta del frontend.
- Home de consumidor con promociones activas, búsqueda, paginación e infinite scroll.
- Diseño responsivo: se adapta a computador, tablet y celular.
- Reserva de promociones con transacción, `with_for_update()`, control de duplicados y cupón UUID4 de 12 caracteres.
- Mis reservas cargadas en paralelo para marcar botones como `Already Reserved`.
- Mapa con Leaflet, geolocalización, marcadores, clustering y actualización automática cada 30 segundos.
- Mapa centrado por defecto en Universidad EIA, sede Las Palmas.
- Panel de restaurante para crear, ver, eliminar promociones y ver reservas con interfaz funcional tipo dashboard.
- Panel admin para crear cuentas internas de restaurante y listar restaurantes registrados.

## Usuarios de prueba

Después de ejecutar `seed.py`:

| Rol | Correo | Contraseña |
|---|---|---|
| Consumidor | consumidor@test.com | Password1 |
| Restaurante principal | restaurante@test.com | Password1 |
| Restaurante adicional | rebelion@test.com | Password1 |
| Restaurante adicional | mikhuna@test.com | Password1 |
| Restaurante adicional | ammazza@test.com | Password1 |
| Restaurante adicional | skyhills@test.com | Password1 |
| Admin | admin@test.com | Password1 |
| Suspendido | suspendido@test.com | Password1 |


## Datos demo de restaurantes

El seed incluye restaurantes reales de referencia en el corredor de Las Palmas / Envigado, cerca de la Universidad EIA sede Las Palmas. Las promociones son ficticias para efectos académicos.

Restaurantes incluidos:

- La Rufina
- REBELION Sabores Salvajes
- Mikhuna Peru Restaurante
- Ammazza Reservado Sede Indiana
- Sky Hills

Las coordenadas son aproximadas y sirven para probar el mapa, marcadores, clustering y actualización automática.

## Cómo ejecutar en Visual Studio Code

### 1. Abrir carpeta

Abre la carpeta `bite-now` en VS Code.

### 2. Backend

En la terminal:

```bash
cd backend
python -m venv venv
```

Activar entorno:

Windows PowerShell:

```bash
venv\Scripts\activate
```

Linux/Mac/WSL:

```bash
source venv/bin/activate
```

Instalar dependencias:

```bash
pip install -r requirements.txt
```

Crear datos iniciales:

```bash
python seed.py
```

Ejecutar servidor:

```bash
python app.py
```

El backend queda en:

```txt
http://127.0.0.1:5000
```

### 3. Frontend

Instala la extensión **Live Server** en VS Code.

Abre este archivo:

```txt
frontend/index.html
```

Clic derecho → **Open with Live Server**.

Recomendado: que abra en:

```txt
http://127.0.0.1:5500/index.html
```

## Nota técnica sobre concurrencia

El endpoint de reserva incluye `.with_for_update()` y transacciones con rollback. SQLite no aplica bloqueos fila-a-fila como PostgreSQL o MySQL, pero el código queda estructurado para cumplir el criterio técnico y migrar fácilmente a una base de datos con soporte real de row-level locking.

## Rutas principales

### Auth

```txt
POST /api/auth/register
POST /api/auth/login
GET  /api/auth/me
```

### Password

```txt
POST /api/password/forgot
POST /api/password/reset
```

### Promotions

```txt
GET    /api/promotions/
POST   /api/promotions/
GET    /api/promotions/<id>
PUT    /api/promotions/<id>
DELETE /api/promotions/<id>
POST   /api/promotions/<id>/reserve
GET    /api/promotions/my-reservations
GET    /api/promotions/restaurant/mine
GET    /api/promotions/restaurant/reservations
```

### Map

```txt
GET /api/map/promotions
```

### Restaurants

```txt
GET  /api/restaurants/
POST /api/restaurants/
```
