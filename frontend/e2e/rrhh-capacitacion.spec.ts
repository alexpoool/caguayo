import { expect, test } from '@playwright/test';

const token = 'x.eyJleHAiOjk5OTk5OTk5OTl9.x';
const funcionalidades = [
  'dashboard',
  'rrhh_capacitacion',
  'rrhh_capacitacion_admin',
  'rrhh_capacitacion_aprobar',
  'rrhh_capacitacion_impartir',
  'rrhh_cursos',
  'rrhh_cursos_admin',
  'rrhh_pdi',
  'rrhh_pdi_admin',
  'rrhh_certificaciones',
  'rrhh_certificaciones_admin',
];

const sesion = {
  token,
  usuario: {
    id_usuario: 1,
    ci: '00000000000',
    nombre: 'Ana',
    primer_apellido: 'Pérez',
    alias: 'ana',
  },
  funcionalidades: funcionalidades.map((nombre, index) => ({
    id_funcionalidad: index + 1,
    nombre,
  })),
  base_datos: 'caguayo_demo',
};

test.beforeEach(async ({ page }) => {
  await page.addInitScript(({ tokenGuardado, usuario, baseDatos, funcionalidades }) => {
    localStorage.setItem('auth_token', tokenGuardado);
    localStorage.setItem('auth_user', JSON.stringify(usuario));
    localStorage.setItem('auth_base_datos', baseDatos);
    localStorage.setItem('auth_funcionalidades', JSON.stringify(funcionalidades));
  }, {
    tokenGuardado: token,
    usuario: sesion.usuario,
    baseDatos: sesion.base_datos,
    funcionalidades: sesion.funcionalidades,
  });

  await page.route('**/api/v1/**', route =>
    route.fulfill({ status: 200, json: [] }),
  );
  await page.route('**/api/v1/auth/me', route =>
    route.fulfill({ status: 200, json: sesion }),
  );
});

test('Capacitación abre con permisos y presenta sus áreas principales', async ({ page }) => {
  await page.goto('/rrhh/capacitacion');

  await expect(
    page.getByRole('heading', { name: 'Gestión de capacitación' }),
  ).toBeVisible();
  await expect(page.getByRole('button', { name: 'Cursos' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Convocatorias' })).toBeVisible();

  await page.getByRole('button', { name: 'Instructores' }).click();
  await expect(
    page.getByRole('heading', { name: 'Instructores activos' }),
  ).toBeVisible();

  await page.getByRole('button', { name: 'Planes de desarrollo' }).click();
  await expect(
    page.getByRole('heading', { name: 'Plan individual de desarrollo' }),
  ).toBeVisible();

  await page.getByRole('button', { name: 'Certificaciones' }).click();
  await expect(
    page.getByRole('heading', { name: 'Certificaciones del empleado' }),
  ).toBeVisible();
});

test('Capacitación no desborda horizontalmente en móvil, tablet y escritorio', async ({ page }) => {
  await page.goto('/rrhh/capacitacion');
  await expect(
    page.getByRole('heading', { name: 'Gestión de capacitación' }),
  ).toBeVisible();

  for (const width of [320, 360, 390, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth -
        document.documentElement.clientWidth,
    );
    expect(overflow, 'desborde a ' + width + 'px').toBeLessThanOrEqual(1);
  }
});


test('crea un curso y asocia una competencia con nivel objetivo', async ({ page }) => {
  let cursoCreado: Record<string, unknown> | null = null;
  let asociacion: Record<string, unknown> | null = null;

  await page.route('**/api/v1/rrhh/capacitacion/cursos', async route => {
    if (route.request().method() === 'POST') {
      const payload = route.request().postDataJSON();
      cursoCreado = {
        id: 1,
        ...payload,
        activo: true,
      };
      await route.fulfill({ status: 201, json: cursoCreado });
      return;
    }
    await route.fulfill({
      status: 200,
      json: cursoCreado ? [cursoCreado] : [],
    });
  });
  await page.route('**/api/v1/rrhh/competencias/catalogo', route =>
    route.fulfill({
      status: 200,
      json: [{ id: 7, codigo: 'COMP-07', nombre: 'Comunicación' }],
    }),
  );
  await page.route('**/api/v1/rrhh/competencias/escalas', route =>
    route.fulfill({
      status: 200,
      json: [{ id: 2, nombre: 'Escala institucional' }],
    }),
  );
  await page.route('**/api/v1/rrhh/competencias/escalas/2/niveles', route =>
    route.fulfill({
      status: 200,
      json: [{ id: 5, codigo: 'N1', etiqueta: 'Básico', escala_id: 2 }],
    }),
  );
  await page.route('**/api/v1/rrhh/capacitacion/cursos/1/competencias', route =>
    route.fulfill({ status: 200, json: [] }),
  );
  await page.route('**/api/v1/rrhh/capacitacion/cursos/1/competencias', async route => {
    if (route.request().method() === 'POST') {
      asociacion = route.request().postDataJSON();
      await route.fulfill({ status: 201, json: { id: 1, ...asociacion } });
      return;
    }
    await route.fulfill({ status: 200, json: [] });
  });

  await page.goto('/rrhh/capacitacion');
  await page.getByLabel('Código').fill('CUR-001');
  await page.getByLabel('Nombre').fill('Curso demo');
  await page.getByLabel('Duración (horas)').fill('8');
  await page.getByRole('button', { name: 'Crear curso' }).click();

  await expect(page.getByRole('button', { name: /Curso demo/ })).toBeVisible();
  await page.getByRole('button', { name: /Curso demo/ }).click();
  await page.getByLabel('Escala').selectOption('2');
  await page.getByLabel('Competencia').selectOption('7');
  await page.getByLabel('Nivel objetivo').selectOption('5');
  await page.getByRole('button', { name: 'Asociar competencia' }).click();

  await expect.poll(() => asociacion).toMatchObject({
    competencia_id: 7,
    escala_id: 2,
    nivel_objetivo_id: 5,
  });
});
