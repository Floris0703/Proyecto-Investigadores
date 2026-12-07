"""Prueba de integración por HTTP contra PHP y datos SQLSRV sintéticos."""
from html.parser import HTMLParser
from http.cookiejar import CookieJar
import os
from pathlib import Path
import socket
import subprocess
from tempfile import TemporaryDirectory
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import HTTPCookieProcessor, build_opener


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.inputs, self.links, self.assets = {}, [], []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'input' and 'name' in attrs:
            self.inputs[attrs['name']] = attrs.get('value', '')
        if tag == 'a' and 'href' in attrs:
            self.links.append(attrs['href'])
        if tag == 'script' and 'src' in attrs:
            self.assets.append(attrs['src'])
        if tag == 'link' and 'href' in attrs and attrs.get('rel') == 'stylesheet':
            self.assets.append(attrs['href'])


def request(client, base, path, data=None, status=200):
    body = urlencode(data).encode() if data is not None else None
    try:
        response = client.open(base + path, body, timeout=5)
    except HTTPError as error:
        response = error
    with response:
        assert response.code == status, (path, response.code, status)
        html = response.read().decode()
        assert not any(word in html for word in ('Warning: ', 'Fatal error: ', 'Deprecated: ')), path
        return urlsplit(response.url).path, html


def validate_assets(client, base, path, html):
    for src in Page(html).assets:
        url = urljoin(base + path, src)
        if url.startswith(base + '/'):
            with client.open(url, timeout=5) as response:
                assert response.status == 200, (path, src)
                assert 'text/html' not in response.headers.get('Content-Type', ''), (path, src)


def exercise(base):
    for role, panel in [('profesor', 'profesores'), ('alumno', 'Alumnos'), ('admin', 'Admin')]:
        client = build_opener(HTTPCookieProcessor(CookieJar()))
        _, home = request(client, base, '/')
        assert 'Landing/index%20-%20copia.html' in home
        path, cover = request(client, base, '/Landing/index%20-%20copia.html')
        assert 'login.php' in Page(cover).links
        validate_assets(client, base, path, cover)
        _, login = request(client, base, '/Landing/login.php')
        path, landing = request(client, base, '/Landing/autenticar.php', {
            'csrf': Page(login).inputs['csrf'], 'correo': role + '@example.test',
            'contrasena': 'local-demo-fixture',
        })
        assert path == '/Landing/Inicio.php', path
        assert 'tescoTreemapData' in landing and '"cantidad":6' in landing
        assert 'convocatoria.php?id=4' in Page(landing).links
        validate_assets(client, base, path, landing)
        path, _ = request(client, base, '/Landing/panel.php')
        assert path == f'/{panel}/index.php', (role, path)
        if role == 'profesor':
            _, form = request(client, base, '/profesores/convocatorias.php')
            request(client, base, '/profesores/convocatorias.php', {
                'csrf': Page(form).inputs['csrf'], 'accion': 'convocatoria',
                'titulo': 'Publicación comprobada por HTTP', 'publicada': '1',
                'fecha_cierre': '2099-12-31',
            })
            _, updated = request(client, base, '/Landing/Inicio.php')
            assert 'Publicación comprobada por HTTP' in updated
        _, detail = request(client, base, '/Landing/convocatoria.php?id=4')
        if role == 'alumno':
            assert 'Postularme' in detail
            fields = {'csrf': Page(detail).inputs['csrf'], 'accion': 'postular', 'convocatoria_id': '4'}
            _, updated = request(client, base, '/Landing/convocatoria.php?id=4', fields)
            assert 'Tu postulación se registró correctamente.' in updated
            assert 'Postularme' not in updated
            request(client, base, '/Landing/convocatoria.php?id=4', fields, status=409)
            _, applications = request(client, base, '/Alumnos/postulaciones.php')
            assert 'Convocatoria demo verificable' in applications
        else:
            assert 'Postularme' not in detail
        print(f'OK: portada, sesión, Landing, convocatoria y panel {role} por HTTP')


def main():
    root = Path(__file__).resolve().parents[1]
    with TemporaryDirectory() as directory, socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
        sock.close()
        base = f'http://127.0.0.1:{port}'
        env = {**os.environ, 'NO_PROXY': '127.0.0.1', 'no_proxy': '127.0.0.1'}
        with open(Path(directory) / 'server.log', 'w+') as log:
            server = subprocess.Popen([
                'php', '-d', f'session.save_path={directory}', '-d', 'display_errors=1', '-d', 'html_errors=0', '-d', 'error_reporting=-1',
                '-d', f'auto_prepend_file={root / "tests/fixtures/http_sqlsrv.php"}',
                '-S', f'127.0.0.1:{port}', '-t', str(root),
            ], stdout=log, stderr=log, env=env)
            try:
                probe = build_opener()
                for _ in range(50):
                    try:
                        request(probe, base, '/')
                        break
                    except URLError:
                        if server.poll() is not None:
                            raise
                        sleep(0.1)
                else:
                    raise RuntimeError('No arrancó el servidor PHP.')
                exercise(base)
            except Exception:
                log.seek(0)
                print(log.read())
                raise
            finally:
                server.terminate()
                server.wait(timeout=5)


if __name__ == '__main__':
    main()
