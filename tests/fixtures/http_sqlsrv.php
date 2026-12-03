<?php
/** Datos sintéticos para el servidor HTTP de pruebas; nunca conectar a SQL Server. */
declare(strict_types=1);
if (PHP_SAPI !== 'cli-server') return;

const SQLSRV_FETCH_ASSOC = 2;
const SQLSRV_ERR_ALL = 0;
function sqlsrv_connect(...$a) { return (object)[]; }
function sqlsrv_free_stmt(...$a) { return true; }
function sqlsrv_errors(...$a) { return []; }
function sqlsrv_fetch_array($s,...$a) { return $s->rows[$s->at++] ?? null; }
function sqlsrv_rows_affected($s) { return $s->affected; }
function sqlsrv_query($conn,$sql,$p=[]) {
  $rows=[]; $affected=0; $id=(int)($p[0]??0);
  $fixture=['ConvocatoriaId'=>4,'Titulo'=>'Convocatoria demo verificable','Descripcion'=>'Prueba de integración',
   'FechaPublicacion'=>new DateTimeImmutable('-1 day'),'FechaInicioRecepcion'=>null,'FechaCierre'=>null,
   'Profesor'=>'Docente de prueba','HorarioColaboracion'=>null,'UrlInformacion'=>null];
  if (str_contains($sql,'SELECT UsuarioId,PasswordHash,EstadoCuenta')) {
    $id=array_search($p[0]??'',[7=>'profesor@example.test',8=>'alumno@example.test',9=>'admin@example.test'],true);
    if ($id) $rows=[['UsuarioId'=>$id,'PasswordHash'=>password_hash('local-demo-fixture',PASSWORD_DEFAULT),'EstadoCuenta'=>'ACTIVO']];
  } elseif (str_contains($sql,'SELECT r.Nombre FROM plataforma.Usuario')) {
    if ($role=[7=>'PROFESOR',8=>'ALUMNO',9=>'ADMIN'][$id]??null) $rows=[['Nombre'=>$role]];
  } elseif (str_contains($sql,"SELECT 'proyectos' AS Categoria")) {
    $rows=[['Categoria'=>'proyectos','Cantidad'=>6],['Categoria'=>'congresos','Cantidad'=>4]];
  } elseif (str_contains($sql,' AS Profesores,')) {
    $rows=[['Profesores'=>1,'Proyectos'=>6,'Articulos'=>0,'Congresos'=>4]];
  } elseif (str_contains($sql,'INSERT INTO academico.Convocatoria')) {
    if ($id !== 7 || $p[4] !== 1 || $p[5] !== '2099-12-31T23:59:59'
        || !str_contains($sql,'THEN SYSDATETIME()')) {
      throw new RuntimeException('Publicación: debe usar la hora de SQL Server y el día de cierre completo.');
    }
    $_SESSION['test_published_title']=$p[1];
    $affected=1;
  } elseif (str_contains($sql,'INSERT INTO academico.Postulacion')) {
    if ($id===8 && (int)$p[1]===4 && empty($_SESSION['test_applied'])) {$_SESSION['test_applied']=true; $affected=1;}
  } elseif (str_contains($sql,'FROM academico.ConvocatoriaHabilidad')) {
    $rows=[['Habilidad'=>'PHP','NivelMinimo'=>'Básico','EsObligatoria'=>1]];
  } elseif (str_contains($sql,'SELECT PostulacionId,Estado,FechaPostulacion')) {
    if (!empty($_SESSION['test_applied'])) $rows=[['PostulacionId'=>1,'Estado'=>'PENDIENTE','FechaPostulacion'=>new DateTimeImmutable()]];
  } elseif (str_contains($sql,'FROM academico.Convocatoria c') && str_contains($sql,'c.FechaPublicacion <= SYSDATETIME()')) {
    if (isset($_SESSION['test_published_title'])) $fixture['Titulo']=$_SESSION['test_published_title'];
    $rows=!$p || $id===4 ? [$fixture] : [];
  } elseif (str_contains($sql,'FROM academico.Postulacion p') && str_contains($sql,'WHERE p.UsuarioId=')) {
    if (!empty($_SESSION['test_applied'])) $rows=[['PostulacionId'=>1,'Estado'=>'PENDIENTE',
      'FechaPostulacion'=>new DateTimeImmutable(),'Titulo'=>$fixture['Titulo'],'ConvocatoriaId'=>4,'FechaCierre'=>null]];
  } elseif (str_contains($sql,'FROM academico.Profesor p') || str_contains($sql,'TOP (1) ProfesorId FROM academico.Profesor')) {
    if($id===7) $rows=[['ProfesorId'=>2,'UsuarioId'=>7,'Nombre'=>'Docente','Correo'=>'profesor@example.test','Departamento'=>'ISC','GradoAcademico'=>'Maestría']];
  } elseif (str_contains($sql,'FROM academico.Alumno a') || str_contains($sql,'TOP (1) AlumnoId FROM academico.Alumno')) {
    if($id===8) $rows=[['AlumnoId'=>3,'UsuarioId'=>8,'Nombre'=>'Estudiante','Correo'=>'alumno@example.test','Matricula'=>'001','Carrera'=>'ISC','Semestre'=>5]];
  } elseif (str_contains($sql,'FROM plataforma.Administrativo') && $id===9) {
    $rows=[['AdministrativoId'=>4,'NumeroEmpleado'=>'TEST-004','UsuarioId'=>9,'Nombre'=>'Admin','Correo'=>'admin@example.test','Cargo'=>'Admin','Area'=>'ISC']];
  }
  return (object)['rows'=>$rows,'at'=>0,'affected'=>$affected];
}
