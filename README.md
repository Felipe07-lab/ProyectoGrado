# Sistema web para la gestión de inventario y ventas en tiendas de barrio

**Proyecto de Grado — UNAD — Ingeniería de Sistemas (202016907)**
**Autores:** Andrés Felipe Pérez Pérez, Andrés Felipe Velandia Naranjo 

Prototipo funcional (Fases 4 y 5) del sistema de información
web para la gestión de inventario y ventas dirigido a tiendas de barrio de la localidad de
Suba, Bogotá.

## Funcionalidades

- Registro e inicio de sesión de tenderos.
- Gestión de productos (CRUD): nombre, categoría, precio de compra/venta, stock, stock mínimo,
  fecha de vencimiento.
- Registro de ventas con descuento automático de inventario.
- Alertas automáticas de stock mínimo y de productos próximos a vencer.
- Reportes de ventas por periodo (hoy / 7 días / 30 días) y de rotación de productos.

## Stack tecnológico

- Backend: Python 3 + Flask + Flask-SQLAlchemy
- Base de datos: SQLite (desarrollo) — migrable a PostgreSQL en producción
- Frontend: HTML5, CSS3, Bootstrap 5, JavaScript
- Control de versiones: Git / GitHub

## Instalación y ejecución local

```bash
python3 -m venv venv
source venv/bin/activate        # En Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

La aplicación quedará disponible en `http://127.0.0.1:5000`. (En Windows también puede usar `py app.py`.)

Al ejecutarse por primera vez, se crea automáticamente una cuenta de demostración:

- **Usuario:** `demo`
- **Contraseña:** `demo1234`

con productos de ejemplo precargados para poder probar el sistema de inmediato.

## Estructura del proyecto

```
tienda-suba/
├── app.py              # Rutas y lógica de la aplicación (controlador)
├── models.py           # Modelos de datos (Tendero, Producto, Venta, DetalleVenta)
├── requirements.txt
├── templates/          # Vistas HTML (Jinja2)
└── static/vendor/      # Bootstrap (CSS/JS) servido localmente
```

## Pruebas automáticas

```bash
pip install pytest
pytest -v
```

Las 13 pruebas verifican los requisitos funcionales y no funcionales del documento maestro
(autenticación, CRUD de productos, descuento de stock, alertas, reportes, aislamiento entre
tenderos, almacenamiento de contraseñas con hash y tiempo de respuesta menor a 2 s).

## Variables de entorno (opcionales)

| Variable | Uso | Valor por defecto |
|---|---|---|
| `SECRET_KEY` | Clave de sesión (obligatoria en producción) | clave de desarrollo |
| `DATABASE_URL` | Cadena de conexión SQLAlchemy | SQLite en `instance/tienda.db` |
| `FLASK_DEBUG` | `1` activa el modo depuración (solo desarrollo) | `0` |
| `HOST` / `PORT` | Dirección y puerto al ejecutar `python app.py` | `127.0.0.1` / `5000` |
| `CREAR_DATOS_DEMO` | `0` evita crear el usuario y productos de demostración | `1` |

## Despliegue

El archivo `Procfile` (`web: gunicorn app:app`) permite desplegarlo en plataformas como Render
o Railway; en PythonAnywhere se apunta el archivo WSGI a `app`. Defina `SECRET_KEY` como
variable de entorno en el servidor.

## Nivel de madurez tecnológica (TRL)

El prototipo cuenta con pruebas funcionales y de rendimiento automatizadas (TRL4: validación
en entorno de laboratorio). El paso a TRL5 requiere la validación con tenderos reales en un
entorno relevante; el protocolo y los resultados se documentan en el documento maestro del
proyecto, de acuerdo con la escala de Colciencias (2018).

## Limitaciones conocidas

- No incluye protección CSRF en los formularios (trabajo futuro: Flask-WTF).
- La base de datos SQLite es adecuada para el piloto; para varios usuarios concurrentes se
  recomienda PostgreSQL.
- Alcance: no incluye facturación electrónica ni integración con proveedores.
