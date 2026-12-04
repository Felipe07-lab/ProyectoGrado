# -*- coding: utf-8 -*-
"""Pruebas funcionales y de rendimiento del prototipo (cliente de pruebas de Flask).

Ejecución:  pip install pytest   y luego   pytest -v
Cada prueba indica entre corchetes el requisito (RF/RNF) del documento maestro que verifica.
"""
import os
import sys
import tempfile
import time
from datetime import timedelta

_tmp = tempfile.mkdtemp()
os.environ['DATABASE_URL'] = 'sqlite:///' + os.path.join(_tmp, 'test.db')
os.environ['CREAR_DATOS_DEMO'] = '0'
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from app import app, db, hoy_local
from models import Tendero, Producto, Venta, DetalleVenta
from werkzeug.security import check_password_hash


@pytest.fixture(autouse=True)
def limpiar_bd():
    with app.app_context():
        db.drop_all()
        db.create_all()
    yield


@pytest.fixture
def client():
    app.config['TESTING'] = True
    return app.test_client()


def registrar(client, usuario='ana', password='clave123', tienda='Tienda Ana'):
    return client.post('/registro', data={
        'nombre': 'Ana Pérez', 'tienda': tienda, 'usuario': usuario, 'password': password},
        follow_redirects=True)


def login(client, usuario='ana', password='clave123'):
    return client.post('/login', data={'usuario': usuario, 'password': password}, follow_redirects=True)


def crear_producto(client, nombre='Arroz', pv='2300', stock='20', minimo='5', venc=''):
    return client.post('/productos/nuevo', data={
        'nombre': nombre, 'categoria': 'Granos', 'precio_compra': '1800', 'precio_venta': pv,
        'stock_actual': stock, 'stock_minimo': minimo, 'fecha_vencimiento': venc},
        follow_redirects=True)


def sesion(client):
    registrar(client)
    login(client)


def producto_por_nombre(nombre):
    with app.app_context():
        p = Producto.query.filter_by(nombre=nombre).first()
        return p.id, p.stock_actual


# ---------------------------------------------------------------- RF01 / RNF02
def test_cp01_registro_e_inicio_de_sesion_RF01(client):
    r = registrar(client)
    assert 'Registro exitoso' in r.get_data(as_text=True)
    r = login(client)
    assert 'Panel principal' in r.get_data(as_text=True)


def test_cp02_credenciales_incorrectas_RF01(client):
    registrar(client)
    r = login(client, password='mala')
    assert 'incorrectos' in r.get_data(as_text=True)


def test_cp03_usuario_duplicado_RF01(client):
    registrar(client)
    r = registrar(client)
    assert 'ya está registrado' in r.get_data(as_text=True)


def test_cp04_contrasena_almacenada_con_hash_RNF02(client):
    registrar(client)
    with app.app_context():
        t = Tendero.query.filter_by(usuario='ana').first()
        assert t.password_hash != 'clave123'
        assert check_password_hash(t.password_hash, 'clave123')


def test_cp05_rutas_protegidas_sin_sesion_RF01(client):
    for ruta in ['/dashboard', '/productos', '/ventas/nueva', '/reportes']:
        r = client.get(ruta)
        assert r.status_code == 302 and '/login' in r.headers['Location']


# ---------------------------------------------------------------- RF02
def test_cp06_crear_editar_y_desactivar_producto_RF02(client):
    sesion(client)
    r = crear_producto(client)
    assert 'registrado correctamente' in r.get_data(as_text=True)
    pid, _ = producto_por_nombre('Arroz')
    r = client.post(f'/productos/{pid}/editar', data={
        'nombre': 'Arroz Premium', 'categoria': 'Granos', 'precio_compra': '1900',
        'precio_venta': '2500', 'stock_actual': '20', 'stock_minimo': '5', 'fecha_vencimiento': ''},
        follow_redirects=True)
    assert 'actualizado' in r.get_data(as_text=True)
    client.post(f'/productos/{pid}/desactivar', follow_redirects=True)
    with app.app_context():
        assert db.session.get(Producto, pid).activo is False


# ---------------------------------------------------------------- RF03 / RF06
def test_cp07_venta_descuenta_stock_y_calcula_total_RF03_RF06(client):
    sesion(client)
    crear_producto(client, 'Arroz', pv='2300', stock='20')
    crear_producto(client, 'Aceite', pv='9800', stock='8')
    a, _ = producto_por_nombre('Arroz')
    b, _ = producto_por_nombre('Aceite')
    client.post('/ventas/nueva', data={'producto_id': [a, b], 'cantidad': ['3', '1']}, follow_redirects=True)
    assert producto_por_nombre('Arroz')[1] == 17
    assert producto_por_nombre('Aceite')[1] == 7
    with app.app_context():
        v = Venta.query.first()
        assert v.total == 3 * 2300 + 1 * 9800
        assert len(v.detalles) == 2


def test_cp08_venta_no_supera_stock_disponible_RF03(client):
    sesion(client)
    crear_producto(client, 'Pan', pv='5800', stock='2')
    pid, _ = producto_por_nombre('Pan')
    r = client.post('/ventas/nueva', data={'producto_id': [pid], 'cantidad': ['10']}, follow_redirects=True)
    assert producto_por_nombre('Pan')[1] == 0
    assert 'ajustó la cantidad' in r.get_data(as_text=True)


# ---------------------------------------------------------------- RF04 / RF05
def test_cp09_alerta_de_stock_minimo_RF04(client):
    sesion(client)
    crear_producto(client, 'Leche', stock='6', minimo='5')
    pid, _ = producto_por_nombre('Leche')
    assert 'Alertas de stock mínimo' in client.get('/dashboard').get_data(as_text=True)
    html = client.get('/dashboard').get_data(as_text=True)
    assert 'Leche — Stock actual' not in html
    client.post('/ventas/nueva', data={'producto_id': [pid], 'cantidad': ['2']})
    html = client.get('/dashboard').get_data(as_text=True)
    assert 'Leche' in html and 'Stock actual: 4' in html


def test_cp10_alerta_de_vencimiento_RF05(client):
    sesion(client)
    crear_producto(client, 'Yogur', venc=(hoy_local() + timedelta(days=3)).isoformat())
    crear_producto(client, 'Lentejas', venc=(hoy_local() + timedelta(days=90)).isoformat())
    html = client.get('/dashboard').get_data(as_text=True)
    assert 'Yogur' in html
    assert 'Lentejas' not in html


# ---------------------------------------------------------------- RF07 / RF08
def test_cp11_reporte_de_ventas_y_rotacion_RF07_RF08(client):
    sesion(client)
    crear_producto(client, 'Arroz', pv='2000', stock='50')
    crear_producto(client, 'Sal', pv='1000', stock='50')
    a, _ = producto_por_nombre('Arroz')
    s, _ = producto_por_nombre('Sal')
    client.post('/ventas/nueva', data={'producto_id': [a, s], 'cantidad': ['5', '1']})
    client.post('/ventas/nueva', data={'producto_id': [a], 'cantidad': ['2']})
    html = client.get('/reportes').get_data(as_text=True)
    assert '$15,000' in html            # 5*2000 + 1*1000 + 2*2000
    assert '2 transacciones' in html
    assert html.index('<td>Arroz</td>') < html.index('<td>Sal</td>')   # rotación ordenada de mayor a menor


# ---------------------------------------------------------------- Seguridad / aislamiento
def test_cp12_un_tendero_no_accede_a_productos_de_otro_RF02(client):
    sesion(client)
    crear_producto(client, 'Privado')
    pid, _ = producto_por_nombre('Privado')
    client.get('/logout')
    registrar(client, usuario='luis', tienda='Tienda Luis')
    login(client, usuario='luis')
    assert client.get(f'/productos/{pid}/editar').status_code == 404
    assert client.post(f'/productos/{pid}/desactivar').status_code == 404


# ---------------------------------------------------------------- RNF03 rendimiento
def test_cp13_tiempo_de_respuesta_menor_a_2_segundos_RNF03(client):
    sesion(client)
    with app.app_context():
        t = Tendero.query.filter_by(usuario='ana').first()
        for i in range(300):
            db.session.add(Producto(tendero_id=t.id, nombre=f'Producto {i}', categoria='X',
                                    precio_compra=1000, precio_venta=1500, stock_actual=50,
                                    stock_minimo=5, activo=True))
        db.session.commit()
    tiempos = {}
    for ruta in ['/dashboard', '/productos', '/ventas/nueva', '/reportes']:
        t0 = time.perf_counter()
        r = client.get(ruta)
        tiempos[ruta] = time.perf_counter() - t0
        assert r.status_code == 200
    print('\nTiempos (s) con 300 productos:', {k: round(v, 3) for k, v in tiempos.items()})
    assert max(tiempos.values()) < 2.0
