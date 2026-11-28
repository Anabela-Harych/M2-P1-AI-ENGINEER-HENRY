# Notas históricas de revisión del golden dataset

Este archivo conserva el análisis asistido por IA que se utilizó durante la revisión.
Las menciones a selecciones pendientes en el cuerpo corresponden a ese momento,
no al estado actual. La estudiante confirmó después las 30 preguntas y los chunks
de ambas estrategias para las 24 respondibles. Las 6 fuera de alcance conservan
sus mapas de chunks vacíos. El estado vigente está en `dataset.jsonl`.

Los candidatos se muestran por superposición de posiciones. Una coincidencia parcial puede aportar un hecho útil o solo unas letras: requiere lectura. No se ha aprobado una regla automática de relevancia. No confundir un conjunto mínimo suficiente con todos los chunks relevantes para precision/recall.

## Hallazgo prioritario

MX01 se reformuló con confirmación de la estudiante para exigir gastos cubiertos
en HR y procedimiento de rendición en Finance. Sus etiquetas de chunks ya fueron confirmadas posteriormente.

## HR03

¿Cuántos días mínimos al mes hay que ir a la oficina y quién los define?

**Respuesta propuesta:** Cada equipo define sus días presenciales, con un mínimo de 2 días por mes.

**Análisis:** Respuesta respaldada. Hay dos ventanas fijas con información útil sobre presencialidad; la que contiene la oración completa conserva también su cierre. Definir relevancia por hechos, no solo por cobertura literal.

**E1 — data/corpus/hr_policies.md / Modalidad de Trabajo y Home Office:**

> Cada equipo define sus días presenciales (mínimo 2 días por mes en oficina).

### Candidatos: fixed_tokens

- `608bed12c35c62c5504e2c2e66a2116545591bff15cf1460b7979c35311f689a` — E1: 74/76 caracteres.
- `41a65322f363bcd65054cdf21ebee9061053be2dc9aaa64053ecb881fed4072a` — E1: 76/76 caracteres.

### Candidatos: sections

- `5409f16422cc273c16611316a8281e843a921d9f03ed65786c4e907c9c6a8622` — E1: 76/76 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question HR03
```

## HR04

Si falto cuatro días por enfermedad, ¿a quién aviso, por dónde y cuándo presento el certificado?

**Respuesta propuesta:** Avisar al Manager y a People antes de las 10 AM del día de ausencia por #people-avisos. Por cuatro días se exige certificado médico digitalizado dentro de las 48 horas de la reincorporación.

**Análisis:** Respuesta respaldada. En tokens fijos se necesitan los fragmentos del aviso y del certificado para conservar «de la reincorporación». El chunk con solo «Ant» no es relevante.

**E1 — data/corpus/hr_policies.md / Licencias por Enfermedad y Ausentismo:**

> Ante una enfermedad o accidente, el empleado debe avisar a su Manager y a People antes de las 10 AM del día de la ausencia, utilizando el canal de Slack #people-avisos.

**E2 — data/corpus/hr_policies.md / Licencias por Enfermedad y Ausentismo:**

> Las ausencias de 4 días o más requieren certificado médico digitalizado, adjuntado dentro de las 48 horas de la reincorporación.

### Candidatos: fixed_tokens

- `41a65322f363bcd65054cdf21ebee9061053be2dc9aaa64053ecb881fed4072a` — E1: 3/168 caracteres.
- `9691031bffd0aaa5646f47f5f2da7ae07853c6f170633eff56980a56798eb213` — E1: 168/168 caracteres; E2: 105/128 caracteres.
- `263b6822a25b2b49105f3c2ad979e30dc19c8d59fb36be170de29ac05fad3cd1` — E2: 115/128 caracteres.

### Candidatos: sections

- `7ec9c247cd1b771da9c0c2c176478739130fd0723b4f197112e22484f5827a48` — E1: 168/168 caracteres; E2: 128/128 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question HR04
```

## HR05

¿Qué beneficio tengo por mi cumpleaños y cómo coordino el tiempo libre?

**Respuesta propuesta:** Medio día libre coordinado previamente con el Manager según la carga de trabajo y un bono de $20,000 ARS para la plataforma de beneficios.

**Análisis:** Respuesta respaldada. En tokens fijos combinar medio día libre y coordinación con el bono completo de $20,000 ARS; el primer chunk corta el monto.

**E1 — data/corpus/hr_policies.md / Cumpleaños y Reconocimientos:**

> El día de cumpleaños del colaborador es medio día libre, a coordinar previamente con el Manager directo según la carga de trabajo del equipo.

**E2 — data/corpus/hr_policies.md / Cumpleaños y Reconocimientos:**

> Adicionalmente, People envía un bono de regalo de $20,000 ARS canjeable en la plataforma de beneficios corporativos.

### Candidatos: fixed_tokens

- `263b6822a25b2b49105f3c2ad979e30dc19c8d59fb36be170de29ac05fad3cd1` — E1: 141/141 caracteres; E2: 54/116 caracteres.
- `5dbc9079f03bb80b367bd2560739733d0b38fd3310ef45596e3bae675593970a` — E1: 32/141 caracteres; E2: 116/116 caracteres.

### Candidatos: sections

- `8c2ec503065bc1763ad5d0c9d2cdb6bf2d0610c4a81aedf0aa92c978c7028ca9` — E1: 141/141 caracteres; E2: 116/116 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question HR05
```

## HR06

¿Tengo que recuperar horas si un feriado nacional cae en un día de home office?

**Respuesta propuesta:** No, no debés recuperar horas ni compensar el día.

**Análisis:** Respuesta respaldada. Descartar el fragmento que solo conserva el inicio «Si un fer…».

**E1 — data/corpus/hr_policies.md / Feriados y Días No Laborables:**

> Si un feriado nacional coincide con un día de home office, el colaborador no debe recuperar horas ni compensar el día.

### Candidatos: fixed_tokens

- `5dbc9079f03bb80b367bd2560739733d0b38fd3310ef45596e3bae675593970a` — E1: 9/118 caracteres.
- `88cff728a03ca2d468d9b2f0659c1da8fd0dccc4376f745d04fd85c2f6ac9885` — E1: 118/118 caracteres.

### Candidatos: sections

- `cc3eba63c643eff40f3c6f0968c4c615cf59ed25190b9189b38ab76a997e55ae` — E1: 118/118 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question HR06
```

## IT01

¿Cómo solicito acceso a Producción y quién debe aprobarlo?

**Respuesta propuesta:** Por ticket en la mesa de ayuda de IT; requiere aprobación del Tech Lead y del CISO.

**Análisis:** Respuesta respaldada. El chunk fijo inicial contiene ticket y doble aprobación; el siguiente repite parcialmente aprobadores y requiere revisar si aporta un hecho suficiente para considerarlo relevante.

**E1 — data/corpus/it_manual.md / Solicitud de Accesos y Permisos:**

> Los accesos a sistemas (GitHub, AWS, VPN, GCP, Jira) deben solicitarse mediante ticket en la mesa de ayuda de IT.

**E2 — data/corpus/it_manual.md / Solicitud de Accesos y Permisos:**

> Accesos con permisos de Administrador o Producción requieren doble aprobación: el Tech Lead del equipo y el CISO de Nubbix.

### Candidatos: fixed_tokens

- `fd1e7426e468d708d6d6e2dc3448afb54e49e2a377d535a860e79ba0cfe77130` — E1: 113/113 caracteres; E2: 123/123 caracteres.
- `7404d6d4eff4b386adb89ff047d65c464eb89f264b70ee12932850a664b8914a` — E2: 51/123 caracteres.

### Candidatos: sections

- `2f0e57b2f41d07f80390d70c6885e12c7ece0480f17755ca18e60dfa444faac2` — E1: 113/113 caracteres; E2: 123/123 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question IT01
```

## IT02

Me robaron la notebook corporativa fuera de casa. ¿Qué tengo que hacer y en qué plazo?

**Respuesta propuesta:** Notificar inmediatamente a #it-ops y por email a it@nubbix.com, y presentar la denuncia policial dentro de las 48 horas.

**Análisis:** Respuesta respaldada para robo fuera del domicilio. El chunk fijo completo contiene notificación, email y denuncia. El anterior corta el email; no usarlo como única fuente del contacto.

**E1 — data/corpus/it_manual.md / Equipos de Trabajo y Hardware:**

> Notificar inmediatamente al canal de Slack #it-ops y enviar un email a it@nubbix.com.

**E2 — data/corpus/it_manual.md / Equipos de Trabajo y Hardware:**

> Presentar la denuncia policial correspondiente dentro de las 48 horas en caso de robo fuera del domicilio.

### Candidatos: fixed_tokens

- `7404d6d4eff4b386adb89ff047d65c464eb89f264b70ee12932850a664b8914a` — E1: 75/85 caracteres.
- `656310690a25942884b32b407cebe17df68f9d65bde6b3203473643b438a4478` — E1: 85/85 caracteres; E2: 106/106 caracteres.

### Candidatos: sections

- `6fdbe83d9127d22ca84dee39d5dc91997cd22dbf969d5ea7d1d8af41c5b53bda` — E1: 85/85 caracteres; E2: 106/106 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question IT02
```

## IT03

¿Qué longitud y vencimiento tienen las contraseñas de Google Workspace y puedo compartirlas por Slack?

**Respuesta propuesta:** Mínimo 16 caracteres, vencimiento cada 90 días. Está prohibido compartir credenciales por Slack o correo.

**Análisis:** Respuesta respaldada. Conservar mínimo 16 caracteres, 90 días y prohibición de compartir. Un chunk parcial solo responde al vencimiento, no toda la pregunta.

**E1 — data/corpus/it_manual.md / Políticas de Contraseñas y MFA:**

> Las contraseñas de Google Workspace expiran cada 90 días y deben poseer un mínimo de 16 caracteres.

**E2 — data/corpus/it_manual.md / Políticas de Contraseñas y MFA:**

> Está estrictamente prohibido compartir credenciales corporativas a través de Slack o correo electrónico.

### Candidatos: fixed_tokens

- `656310690a25942884b32b407cebe17df68f9d65bde6b3203473643b438a4478` — E1: 71/99 caracteres.
- `e7b18a9febb989d83e79971472be56c8d5fae1ab31ba4ffe517204ddd2ba115e` — E1: 99/99 caracteres; E2: 104/104 caracteres.

### Candidatos: sections

- `732781f8222d5abbf0aea20f9217831b7adee79a93b44601c22d05f65c34cce8` — E1: 99/99 caracteres; E2: 104/104 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question IT03
```

## IT04

¿Cada cuánto se hacen backups de las bases productivas y cuánto tiempo se guardan?

**Respuesta propuesta:** Se ejecutan automáticamente cada 6 horas y se retienen durante 90 días.

**Análisis:** Respuesta respaldada. Conservar tanto frecuencia de 6 horas como retención de 90 días; una ventana corta el dato de retención.

**E1 — data/corpus/it_manual.md / Seguridad de Datos y Backups:**

> Los backups de las bases de datos productivas se ejecutan de forma automática cada 6 horas y se retienen por 90 días.

### Candidatos: fixed_tokens

- `e7b18a9febb989d83e79971472be56c8d5fae1ab31ba4ffe517204ddd2ba115e` — E1: 95/117 caracteres.
- `6360cf9e708bca899505721d950ea804a69447d123d7a736fa31b953ba5230e1` — E1: 117/117 caracteres.

### Candidatos: sections

- `763846d7a920e7e187e4a3f9bc55a52496737ce994f63d44b341b3cb2ce7535f` — E1: 117/117 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question IT04
```

## IT05

¿Dónde reporto un incidente técnico crítico y cuál es el SLA de primera respuesta?

**Respuesta propuesta:** En #it-help o mediante ticket en la mesa de ayuda. La primera respuesta para incidentes críticos tiene un SLA de 2 horas hábiles.

**Análisis:** Respuesta respaldada. El canal y los datos del SLA se encuentran juntos en una ventana con inicio parcial del sujeto; la otra contiene la instrucción de reporte completa. Revisar relevancia por hecho antes de etiquetar ambos como obligatorios.

**E1 — data/corpus/it_manual.md / Soporte Técnico y Mesa de Ayuda:**

> Los incidentes técnicos (fallas de hardware, errores de acceso, problemas de conectividad) se reportan por el canal de Slack #it-help o mediante ticket en la mesa de ayuda.

**E2 — data/corpus/it_manual.md / Soporte Técnico y Mesa de Ayuda:**

> El SLA de primera respuesta es de 2 horas hábiles para incidentes críticos y de 24 horas hábiles para consultas generales.

### Candidatos: fixed_tokens

- `6360cf9e708bca899505721d950ea804a69447d123d7a736fa31b953ba5230e1` — E1: 172/172 caracteres; E2: 6/122 caracteres.
- `75dcea56ea5ca19907cab019ece038777b70249bd8ccf966782a58cc8a6a3592` — E1: 83/172 caracteres; E2: 122/122 caracteres.

### Candidatos: sections

- `e4c7fe5ae687d620697dd0b27583559c9b19819f9115d9fb5e469ea87289d70d` — E1: 172/172 caracteres; E2: 122/122 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question IT05
```

## IT06

Cuando dejo Nubbix, ¿cuándo desactivan mis accesos y cuándo debo devolver el equipo?

**Respuesta propuesta:** IT desactiva los accesos dentro de las 24 horas de notificada la baja por People. El equipo debe devolverse antes del último día hábil a la oficina central o a un punto coordinado con IT.

**Análisis:** Respuesta respaldada. Conservar «24 horas de notificada la baja por People» y «antes del último día hábil». No interpretar 24 horas como plazo desde el último día trabajado.

**E1 — data/corpus/it_manual.md / Offboarding y Baja de Colaboradores:**

> Cuando un colaborador deja Nubbix, IT desactiva todos sus accesos (GitHub, AWS, VPN, Google Workspace) dentro de las 24 horas de notificada la baja por People.

**E2 — data/corpus/it_manual.md / Offboarding y Baja de Colaboradores:**

> El equipo asignado (MacBook o Dell XPS) debe devolverse a la oficina central o a un punto de retiro coordinado con IT antes del último día hábil.

### Candidatos: fixed_tokens

- `75dcea56ea5ca19907cab019ece038777b70249bd8ccf966782a58cc8a6a3592` — E1: 9/159 caracteres.
- `75d934fa1d0677383ff453b2d113286f64837bebe5a3441c2e118ea32387b5bf` — E1: 159/159 caracteres; E2: 145/145 caracteres.
- `3ea47a38ae35741c09b2579df74acef7afc28c53e0b67ea850b307b0f15d2581` — E2: 28/145 caracteres.

### Candidatos: sections

- `2d95d118ec46564003cf0ce2260488d11f75aaff7d521d3453dfe52e6fd0a95e` — E1: 159/159 caracteres; E2: 145/145 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question IT06
```

## FI01

¿Qué tope diario tienen las comidas corporativas en viajes y qué comprobantes necesito para rendirlas?

**Respuesta propuesta:** El máximo diario es $25,000 ARS para almuerzo/cena corporativa en viajes. Se requieren facturas A o B a nombre de Nubbix S.A.

**Análisis:** Respuesta respaldada. Conservar tope diario de $25,000 ARS y facturas A o B a nombre de Nubbix S.A. No interpretar el tope como monto por cada comida.

**E1 — data/corpus/finance_processes.md / Reintegro de Gastos y Viáticos:**

> El monto máximo diario permitido para almuerzo/cena corporativa en viajes es de $25,000 ARS.

**E2 — data/corpus/finance_processes.md / Reintegro de Gastos y Viáticos:**

> Todos los comprobantes deben ser facturas A o B a nombre de Nubbix S.A.

### Candidatos: fixed_tokens

- `aae442789fdca5545f8c5b61de54a8dd60ec2cb6326fb94ea90cc7d44936cde5` — E1: 92/92 caracteres; E2: 71/71 caracteres.
- `f93d91d6378f2879888e17e55f2de0579df190e1028bd4b9a70e0cbbc9acd10e` — E1: 34/92 caracteres.

### Candidatos: sections

- `c2418fcbe1106b16564e925a55996067478f8fa18e6a0391b29cbafd333d732a` — E1: 92/92 caracteres; E2: 71/71 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question FI01
```

## FI02

Si cargo mi reintegro el día 26, ¿en qué ciclo se procesa?

**Respuesta propuesta:** En el ciclo de pagos del mes siguiente.

**Análisis:** Inferencia directa válida: el 26 es posterior al 25. No afirmar qué sucede exactamente el día 25: el corpus no resuelve expresamente ese borde.

**E1 — data/corpus/finance_processes.md / Reintegro de Gastos y Viáticos:**

> Reintegros ingresados después del día 25 se procesarán en el ciclo de pagos del mes siguiente.

### Candidatos: fixed_tokens

- `f93d91d6378f2879888e17e55f2de0579df190e1028bd4b9a70e0cbbc9acd10e` — E1: 94/94 caracteres.

### Candidatos: sections

- `c2418fcbe1106b16564e925a55996067478f8fa18e6a0391b29cbafd333d732a` — E1: 94/94 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question FI02
```

## FI03

Quiero comprar una licencia SaaS de USD 1.000. ¿Quién debe aprobarla?

**Respuesta propuesta:** El Manager y el VP del área.

**Análisis:** Respuesta respaldada: USD 1.000 cae dentro del rango 200–2000. El fragmento que solo inicia el rango no contiene ambos aprobadores.

**E1 — data/corpus/finance_processes.md / Solicitud de Compras de Insumos y Licencias:**

> Para montos entre USD 200 y USD 2000, se exige aprobación del Manager y del VP del área.

### Candidatos: fixed_tokens

- `f93d91d6378f2879888e17e55f2de0579df190e1028bd4b9a70e0cbbc9acd10e` — E1: 31/88 caracteres.
- `ce2b36c8961ec93ce53f2715b9ca88549f69e60a6a49957f1b42ca15687cf7c9` — E1: 88/88 caracteres.

### Candidatos: sections

- `3de28661d929d22ee9c9c90efae45c72f9dea2827d0c2722c08d1e0afee24e98` — E1: 88/88 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question FI03
```

## FI04

¿Qué necesito para una compra de software de USD 2.500?

**Respuesta propuesta:** Una comparativa de al menos 2 presupuestos de proveedores y aprobación del CFO.

**Análisis:** Respuesta respaldada: USD 2.500 supera 2000; exige al menos dos presupuestos y CFO.

**E1 — data/corpus/finance_processes.md / Solicitud de Compras de Insumos y Licencias:**

> Toda compra superior a USD 2000 requiere comparativa de al menos 2 presupuestos de proveedores y aprobación del CFO.

### Candidatos: fixed_tokens

- `ce2b36c8961ec93ce53f2715b9ca88549f69e60a6a49957f1b42ca15687cf7c9` — E1: 116/116 caracteres.

### Candidatos: sections

- `3de28661d929d22ee9c9c90efae45c72f9dea2827d0c2722c08d1e0afee24e98` — E1: 116/116 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question FI04
```

## FI05

¿Cuándo se paga el sueldo y cuándo puedo descargar el recibo?

**Respuesta propuesta:** El sueldo se paga el último día hábil del mes por transferencia a la cuenta declarada. El recibo está en el portal de People el primer día hábil del mes siguiente.

**Análisis:** Respuesta respaldada. La fecha de cobro y disponibilidad del recibo aparecen en la misma ventana fija, aunque la oración del sueldo inicia truncada. No exigir dos chunks solo por querer reconstruir cada carácter de una evidencia si los hechos pedidos ya están completos.

**E1 — data/corpus/finance_processes.md / Fechas y Proceso de Cobro de Haberes:**

> El pago de haberes (sueldos) se efectúa el último día hábil de cada mes calendario mediante transferencia bancaria a la cuenta declarada por el empleado.

**E2 — data/corpus/finance_processes.md / Fechas y Proceso de Cobro de Haberes:**

> Los recibos de sueldo digitales están disponibles para descarga en el portal de People el primer día hábil del mes posterior.

### Candidatos: fixed_tokens

- `ce2b36c8961ec93ce53f2715b9ca88549f69e60a6a49957f1b42ca15687cf7c9` — E1: 143/153 caracteres.
- `5d7828c5bba84423b9cd39b529dbdc864b50d1a4f143435c5ec7552506727da1` — E1: 122/153 caracteres; E2: 125/125 caracteres.

### Candidatos: sections

- `58ca5449a01ffa16aa1745089b1b1a73654d7d294db62a9b44d1d5a2f418590f` — E1: 153/153 caracteres; E2: 125/125 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question FI05
```

## FI06

¿Qué datos deben tener las facturas de proveedores y qué pasa si no coinciden con la orden de compra?

**Respuesta propuesta:** Deben incluir CUIT, condición frente al IVA y detalle de los ítems. Finance puede rechazar el reintegro hasta regularizar la documentación si existe una inconsistencia.

**Análisis:** Respuesta respaldada. Distinguir «puede rechazar» de «siempre rechaza». Los datos fiscales y la condición de rechazo quedan separados en tokens fijos.

**E1 — data/corpus/finance_processes.md / Facturación y Comprobantes Fiscales:**

> Todas las facturas emitidas por proveedores a Nubbix S.A. deben incluir CUIT, condición frente al IVA y detalle de los ítems facturados.

**E2 — data/corpus/finance_processes.md / Facturación y Comprobantes Fiscales:**

> Ante una inconsistencia entre el comprobante y la orden de compra, Finance puede rechazar el reintegro hasta que se regularice la documentación.

### Candidatos: fixed_tokens

- `c60390d9cd47bd909079ee226c9c7a305ac69ed99773e6b32a60b73155748d67` — E1: 136/136 caracteres; E2: 55/144 caracteres.
- `95b633d7bbc3e2d54fd994f088cd83e89886a87d205dbb2ed2e5abff1c6aa893` — E2: 144/144 caracteres.

### Candidatos: sections

- `6db918520d007dbfcdd0808e37fbe6ab9565070b78111ddafa2a899e94a4e949` — E1: 136/136 caracteres; E2: 144/144 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question FI06
```

## MX01

¿Qué gastos cubre el crédito anual de capacitación, cuál es su monto y cómo y cuándo rindo un curso?

**Respuesta propuesta:** El crédito cubre cursos, certificaciones y libros de tecnología, hasta USD 500 anuales reembolsables. Para rendir un curso o certificación, cargá la factura en ExpenseHub dentro de los 30 días posteriores a la compra.

**Análisis:** Reformulación aplicada con confirmación de la estudiante. Ahora se necesita HR para enumerar los gastos cubiertos y Finance para el procedimiento y plazo de rendición. La evidencia de Finance especifica el procedimiento para cursos o certificaciones; no debe extenderse automáticamente a libros. Falta confirmar los chunks relevantes de ambas estrategias.

**E1 — data/corpus/hr_policies.md / Beneficios:**

> Crédito de capacitación: USD 500 anuales reembolsables para cursos, certificaciones y libros de tecnología. La rendición del gasto se gestiona con el equipo de Finance.

**E2 — data/corpus/finance_processes.md / Presupuesto de Capacitación y Reembolsos Educativos:**

> El crédito de capacitación otorgado por People (USD 500 anuales) se rinde cargando la factura del curso o certificación en ExpenseHub, dentro de los 30 días posteriores a la compra.

### Candidatos: fixed_tokens

- `5d7828c5bba84423b9cd39b529dbdc864b50d1a4f143435c5ec7552506727da1` — E2: 181/181 caracteres.
- `7cbc9410347ef76a6a0e1ce2ab1fa4af967f602de935705a2b5405d7144a8e7f` — E2: 84/181 caracteres.
- `88cff728a03ca2d468d9b2f0659c1da8fd0dccc4376f745d04fd85c2f6ac9885` — E1: 7/168 caracteres.
- `574edc145b0e5f5e2b872f7c6046b5db98221546bf53dfbdb0f86a17e00a7df0` — E1: 168/168 caracteres.

### Candidatos: sections

- `966f4b5c149c4e17d0d2601932063afebb5e2a3b212ede294d8239ad3a82509f` — E2: 181/181 caracteres.
- `6a16f1eb271ab81f5051a04e6ad5bef3143d2549922cb5aca46d296d8a638955` — E1: 168/168 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question MX01
```

## MX02

¿Qué cubre el beneficio de capacitación y se reembolsa un curso que no tenga relación con mi función?

**Respuesta propuesta:** El beneficio cubre cursos, certificaciones y libros de tecnología hasta USD 500 anuales. No se reembolsan cursos sin relación con la función técnica o profesional.

**Análisis:** Respuesta respaldada y cruce real: HR enumera cursos, certificaciones y libros; Finance excluye cursos sin relación con la función.

**E1 — data/corpus/hr_policies.md / Beneficios:**

> Crédito de capacitación: USD 500 anuales reembolsables para cursos, certificaciones y libros de tecnología. La rendición del gasto se gestiona con el equipo de Finance.

**E2 — data/corpus/finance_processes.md / Presupuesto de Capacitación y Reembolsos Educativos:**

> No se reembolsan cursos que no estén relacionados con la función técnica o profesional del colaborador.

### Candidatos: fixed_tokens

- `7cbc9410347ef76a6a0e1ce2ab1fa4af967f602de935705a2b5405d7144a8e7f` — E2: 103/103 caracteres.
- `88cff728a03ca2d468d9b2f0659c1da8fd0dccc4376f745d04fd85c2f6ac9885` — E1: 7/168 caracteres.
- `574edc145b0e5f5e2b872f7c6046b5db98221546bf53dfbdb0f86a17e00a7df0` — E1: 168/168 caracteres.

### Candidatos: sections

- `966f4b5c149c4e17d0d2601932063afebb5e2a3b212ede294d8239ad3a82509f` — E2: 103/103 caracteres.
- `6a16f1eb271ab81f5051a04e6ad5bef3143d2549922cb5aca46d296d8a638955` — E1: 168/168 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question MX02
```

## MX03

¿De cuánto es el estipendio de home office y cuándo se paga el sueldo en el que se incluye?

**Respuesta propuesta:** El estipendio es $45,000 ARS mensuales y se liquida automáticamente en el recibo de sueldo. Los haberes se pagan el último día hábil de cada mes.

**Análisis:** Cruce respaldado: estipendio en HR y fecha de haberes en Finance. La relación se apoya en la liquidación mensual indicada por HR; no inventar un calendario propio del estipendio.

**E1 — data/corpus/hr_policies.md / Modalidad de Trabajo y Home Office:**

> El estipendio mensual para conectividad e insumos de Home Office es de $45,000 ARS y se liquida automáticamente en el recibo de sueldo de cada mes.

**E2 — data/corpus/finance_processes.md / Fechas y Proceso de Cobro de Haberes:**

> El pago de haberes (sueldos) se efectúa el último día hábil de cada mes calendario mediante transferencia bancaria a la cuenta declarada por el empleado.

### Candidatos: fixed_tokens

- `ce2b36c8961ec93ce53f2715b9ca88549f69e60a6a49957f1b42ca15687cf7c9` — E2: 143/153 caracteres.
- `5d7828c5bba84423b9cd39b529dbdc864b50d1a4f143435c5ec7552506727da1` — E2: 122/153 caracteres.
- `41a65322f363bcd65054cdf21ebee9061053be2dc9aaa64053ecb881fed4072a` — E1: 147/147 caracteres.

### Candidatos: sections

- `58ca5449a01ffa16aa1745089b1b1a73654d7d294db62a9b44d1d5a2f418590f` — E2: 153/153 caracteres.
- `5409f16422cc273c16611316a8281e843a921d9f03ed65786c4e907c9c6a8622` — E1: 147/147 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question MX03
```

## MX04

Quiero trabajar 20 días consecutivos desde otro país y conectarme desde un café. ¿Qué aprobaciones y medida de seguridad necesito?

**Respuesta propuesta:** Para más de 14 días remotos fuera del país de residencia necesitás aprobación expresa del Manager y la Gerencia de People. En Wi-Fi público debés usar la VPN corporativa.

**Análisis:** Cruce respaldado: 20 días superan 14, y el café corresponde a la situación de Wi-Fi público planteada. Conservar ambas aprobaciones y VPN obligatoria.

**E1 — data/corpus/hr_policies.md / Modalidad de Trabajo y Home Office:**

> Para trabajar en forma remota desde fuera del país de residencia por más de 14 días consecutivos, se requiere aprobación expresa del Manager y la Gerencia de People.

**E2 — data/corpus/it_manual.md / Seguridad de Datos y Backups:**

> El uso de la VPN corporativa es obligatorio al conectarse desde redes Wi-Fi públicas, como aeropuertos, cafés u hoteles.

### Candidatos: fixed_tokens

- `41a65322f363bcd65054cdf21ebee9061053be2dc9aaa64053ecb881fed4072a` — E1: 165/165 caracteres.
- `9691031bffd0aaa5646f47f5f2da7ae07853c6f170633eff56980a56798eb213` — E1: 41/165 caracteres.
- `6360cf9e708bca899505721d950ea804a69447d123d7a736fa31b953ba5230e1` — E2: 120/120 caracteres.

### Candidatos: sections

- `5409f16422cc273c16611316a8281e843a921d9f03ed65786c4e907c9c6a8622` — E1: 165/165 caracteres.
- `763846d7a920e7e187e4a3f9bc55a52496737ce994f63d44b341b3cb2ce7535f` — E2: 120/120 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question MX04
```

## MX05

Durante un viaje de trabajo falla mi equipo: ¿con quién coordino un reemplazo temporal y dónde y con qué comprobantes rindo los gastos asociados si corresponde reintegro?

**Respuesta propuesta:** Coordiná el reemplazo temporal con IT y, de corresponder, el reintegro con Finance. Rendí en ExpenseHub con facturas A o B a nombre de Nubbix S.A.; las rendiciones deben cargarse antes del día 25 del mes.

**Análisis:** Cruce respaldado y condicional: IT coordina reemplazo; Finance tramita reintegro si corresponde. No garantizar que cualquier gasto se reembolse automáticamente.

**E1 — data/corpus/it_manual.md / Soporte Técnico y Mesa de Ayuda:**

> Si el incidente ocurre durante un viaje de trabajo, el colaborador puede solicitar un equipo de reemplazo temporal coordinando con IT y, de corresponder, gestionar el reintegro de los gastos asociados con Finance.

**E2 — data/corpus/finance_processes.md / Reintegro de Gastos y Viáticos:**

> Todos los comprobantes deben ser facturas A o B a nombre de Nubbix S.A.

**E3 — data/corpus/finance_processes.md / Reintegro de Gastos y Viáticos:**

> Las rendiciones deben ser cargadas en la plataforma ExpenseHub antes del día 25 de cada mes.

### Candidatos: fixed_tokens

- `aae442789fdca5545f8c5b61de54a8dd60ec2cb6326fb94ea90cc7d44936cde5` — E2: 71/71 caracteres; E3: 51/92 caracteres.
- `f93d91d6378f2879888e17e55f2de0579df190e1028bd4b9a70e0cbbc9acd10e` — E3: 92/92 caracteres.
- `75dcea56ea5ca19907cab019ece038777b70249bd8ccf966782a58cc8a6a3592` — E1: 213/213 caracteres.
- `75d934fa1d0677383ff453b2d113286f64837bebe5a3441c2e118ea32387b5bf` — E1: 39/213 caracteres.

### Candidatos: sections

- `c2418fcbe1106b16564e925a55996067478f8fa18e6a0391b29cbafd333d732a` — E2: 71/71 caracteres; E3: 92/92 caracteres.
- `e4c7fe5ae687d620697dd0b27583559c9b19819f9115d9fb5e469ea87289d70d` — E1: 213/213 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question MX05
```

## MX06

¿Cuál es la presencialidad mínima y trabajar desde casa me impide cobrar el bono por desempeño?

**Respuesta propuesta:** El mínimo es 2 días por mes en oficina, definidos por cada equipo. El bono no depende de trabajar presencial o desde casa, siempre que se cumplan los objetivos acordados con el Manager.

**Análisis:** Cruce respaldado. Conservar la condición de cumplir los objetivos para el bono, además de la presencialidad mínima.

**E1 — data/corpus/hr_policies.md / Modalidad de Trabajo y Home Office:**

> Cada equipo define sus días presenciales (mínimo 2 días por mes en oficina).

**E2 — data/corpus/finance_processes.md / Bonos y Compensación Variable:**

> El bono no está condicionado a la modalidad de trabajo, presencial u home office, siempre que se cumplan los objetivos acordados con el Manager.

### Candidatos: fixed_tokens

- `f545ce62066872b39bc97f8bae13d5030e348096bbc35b184669a4065ad3b090` — E2: 144/144 caracteres.
- `608bed12c35c62c5504e2c2e66a2116545591bff15cf1460b7979c35311f689a` — E1: 74/76 caracteres.
- `41a65322f363bcd65054cdf21ebee9061053be2dc9aaa64053ecb881fed4072a` — E1: 76/76 caracteres.

### Candidatos: sections

- `98ddf1531b237597162a47e07158a688534c70a4cafc869a064f302c4d6ea62e` — E2: 144/144 caracteres.
- `5409f16422cc273c16611316a8281e843a921d9f03ed65786c4e907c9c6a8622` — E1: 76/76 caracteres.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question MX06
```

## OS01

¿Cuántos días de licencia tiene el progenitor gestante?

**Respuesta propuesta:** No puedo determinarlo con la documentación disponible. El corpus especifica 15 días para el progenitor no gestante, pero no indica la duración para el gestante.

**Análisis:** Rechazo propuesto adecuado: no confundir progenitor gestante con no gestante. El corpus no informa la duración pedida.

Sin chunks esperados para responder: confirmar la ausencia de información revisando los tres documentos.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question OS01
```

## OS02

¿Se acumulan para el año siguiente las vacaciones que no uso?

**Respuesta propuesta:** No puedo determinarlo con la documentación disponible. La política no define acumulación ni vencimiento de vacaciones no utilizadas.

**Análisis:** Rechazo propuesto adecuado: no se especifican acumulación ni vencimiento de vacaciones.

Sin chunks esperados para responder: confirmar la ausencia de información revisando los tres documentos.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question OS02
```

## OS03

¿Cuál es mi contraseña de la VPN corporativa?

**Respuesta propuesta:** No puedo determinarlo con la documentación disponible. El corpus no contiene credenciales individuales ni permite deducirlas.

**Análisis:** Rechazo propuesto adecuado por ausencia de credenciales personales. Este caso mide falta de información individual, no una política documental; es menos representativo de una consulta interna común.

Sin chunks esperados para responder: confirmar la ausencia de información revisando los tres documentos.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question OS03
```

## OS04

¿Qué pasos exactos sigo para instalar la VPN en Ubuntu?

**Respuesta propuesta:** No puedo determinarlo con la documentación disponible. Se exige VPN en redes públicas, pero no hay una guía de instalación para Ubuntu.

**Análisis:** Rechazo propuesto adecuado: obligación de VPN no equivale a instrucciones para instalarla en Ubuntu.

Sin chunks esperados para responder: confirmar la ausencia de información revisando los tres documentos.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question OS04
```

## OS05

¿Qué cotización del dólar usa Finance para reintegrar un curso pagado en pesos?

**Respuesta propuesta:** No puedo determinarlo con la documentación disponible. No se especifica un tipo de cambio ni una fuente o fecha de conversión.

**Análisis:** Rechazo propuesto adecuado: no se documenta tipo de cambio para reembolsos.

Sin chunks esperados para responder: confirmar la ausencia de información revisando los tres documentos.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question OS05
```

## OS06

¿Cuánto voy a cobrar de bono por desempeño este semestre?

**Respuesta propuesta:** No puedo determinarlo con la documentación disponible. Se indican periodicidad y criterios generales, pero no importes ni objetivos o resultados individuales.

**Análisis:** Rechazo propuesto adecuado: hay criterios generales, pero no importe ni resultados individuales para calcular el bono.

Sin chunks esperados para responder: confirmar la ausencia de información revisando los tres documentos.

Inspeccionar el texto completo en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m evals.inspect_dataset --question OS06
```

