# Verificación de la integración del portal
La integración conserva la identidad por sesión de Profesores y los paneles de Alumnos y Administración, e incorpora el treemap y el detalle de convocatorias de Landing. Para una convocatoria nueva, la fecha de cierre introducida por el docente incluye el día completo y su publicación usa el reloj de SQL Server.

## Pruebas automatizadas
El flujo de GitHub Actions valida sintaxis de PHP y del treemap, renderiza páginas por rol y verifica el detalle y la postulación con SQLSRV simulado. También se puede ejecutar `python3 tests/http_smoke.py` con PHP disponible y sin cargar SQLSRV. La prueba usa un servidor temporal en loopback y cuentas sintéticas.

## Comprobación en una instancia de pruebas antes del merge
1. Verificar que la instancia de pruebas tenga el esquema vigente y la migración 004, sin reaplicar el esquema inicial sobre una base con datos.
2. Entrar desde `index.html` con cuentas de prueba de Profesor, Alumno y Admin, y comprobar que cada una abre su panel.
3. Con Profesor, publicar una convocatoria de prueba con cierre el mismo día y verificar que se vea en Landing.
4. Con Alumno, abrir el detalle, postularse y confirmar que solo se registre una vez; con Profesor, confirmar que aparece y que puede abrir el CV de esa postulación.
5. Con Admin, confirmar que puede consultar la convocatoria y la postulación. Comprobar los conteos, las categorías y el aspecto del treemap en desktop y móvil.

Las pruebas con simulación no validan el controlador, los datos ni la instancia real de LocalDB.

Se verificó también en Chromium con datos sintéticos a 390 y 1280 px: inicio de sesión, teselas del treemap, navegación por rol y postulación desde el detalle. La prueba HTTP comprueba que los estilos y scripts locales de la portada y Landing no devuelvan errores.
