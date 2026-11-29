# Revisión de variantes del extra de query expansion

Archivo de origen: `query_variants.jsonl`. Estado humano en `query_variants_review.json`.

SHA256 de las variantes: `a9f537bd0a3b79cb50ea7a23f2bf848d8bf81d77c4a6ecc66b6d4f9eb5388c1f`.

La estudiante confirmó explícitamente las 24 variantes el 2026-11-29, incluidas las observaciones de IT03, FI05 y MX04. La confirmación humana está separada del análisis de IA. No se modificaron variantes, golden ni métricas.

Atención especial: IT03 (extensión/longitud), FI05 (comprobante/recibo), MX04 (medida/medidas). Las observaciones se conservan como trazabilidad; la estudiante confirmó la equivalencia de intención.

## HR01

Estado humano: confirmada.

- **Original:** Llevo ocho meses en Nubbix. ¿Cuántos días de vacaciones tengo y con qué anticipación los solicito?
- **Con errores:** llevo ocho meses en nubbix. cuantos dias de vacasiones tengo y con que anticipacion los solicito
- **Corrección:** Llevo ocho meses en Nubbix. ¿Cuántos días de vacaciones tengo y con cuánta anticipación los solicito?
- **Alternativa:** Tengo ocho meses de antigüedad en Nubbix. ¿Cuántos días de descanso vacacional me corresponden y con cuánto tiempo de anticipación los pido?

**Análisis de IA:** Conserva ocho meses de antigüedad, cantidad de vacaciones y anticipación.

## HR02

Estado humano: confirmada.

- **Original:** Voy a rendir exámenes universitarios: ¿cuántos días de estudio puedo pedir al año y por examen?
- **Con errores:** voy a rendir esamenes universitarios: cuantos dias de estudio puedo pedir al año y por examen
- **Corrección:** Voy a rendir exámenes universitarios: ¿cuántos días de estudio puedo pedir al año y por examen?
- **Alternativa:** Voy a dar exámenes universitarios: ¿cuántos días para estudiar puedo solicitar por año y por examen?

**Análisis de IA:** Conserva exámenes universitarios y ambos límites: por año y por examen.

## HR03

Estado humano: confirmada.

- **Original:** ¿Cuántos días mínimos al mes hay que ir a la oficina y quién los define?
- **Con errores:** cuantos dias minimos al mes hay que ir a la ofisina y quien los define
- **Corrección:** ¿Cuántos días mínimos al mes hay que ir a la oficina y quién los define?
- **Alternativa:** ¿Cuál es la cantidad mínima de días por mes que se debe asistir a la oficina y quién establece esos días?

**Análisis de IA:** Conserva mínimo mensual de presencialidad y quién lo define.

## HR04

Estado humano: confirmada.

- **Original:** Si falto cuatro días por enfermedad, ¿a quién aviso, por dónde y cuándo presento el certificado?
- **Con errores:** si falto cuatro dias por enfermdad, a quien aviso, por donde y cuando presento el sertificado
- **Corrección:** Si falto cuatro días por enfermedad, ¿a quién aviso, por dónde y cuándo presento el certificado?
- **Alternativa:** Si me ausento cuatro días por enfermedad, ¿a quién notifico, por qué medio y cuándo entrego el certificado?

**Análisis de IA:** Conserva cuatro días de enfermedad, destinatario del aviso, canal y plazo del certificado.

## HR05

Estado humano: confirmada.

- **Original:** ¿Qué beneficio tengo por mi cumpleaños y cómo coordino el tiempo libre?
- **Con errores:** que beneficio tengo por mi cumpleaos y como coordino el tiempo libre
- **Corrección:** ¿Qué beneficio tengo por mi cumpleaños y cómo coordino el tiempo libre?
- **Alternativa:** ¿Qué ventaja tengo por mi cumpleaños y de qué manera organizo el tiempo libre?

**Análisis de IA:** Conserva beneficio de cumpleaños y coordinación del tiempo libre.

## HR06

Estado humano: confirmada.

- **Original:** ¿Tengo que recuperar horas si un feriado nacional cae en un día de home office?
- **Con errores:** tengo que recuperar oras si un feriado nacional cae en un dia de home office
- **Corrección:** ¿Tengo que recuperar horas si un feriado nacional cae en un día de home office?
- **Alternativa:** ¿Debo compensar horas si un feriado nacional coincide con un día de trabajo desde casa?

**Análisis de IA:** Conserva feriado nacional en home office y la consulta sobre compensar horas.

## IT01

Estado humano: confirmada.

- **Original:** ¿Cómo solicito acceso a Producción y quién debe aprobarlo?
- **Con errores:** como solicito acseso a produccion y quien debe aprobarlo
- **Corrección:** ¿Cómo solicito acceso a producción y quién debe aprobarlo?
- **Alternativa:** ¿De qué manera puedo pedir acceso a producción y quién debe dar su aprobación?

**Análisis de IA:** Conserva acceso a Producción, solicitud y aprobador.

## IT02

Estado humano: confirmada.

- **Original:** Me robaron la notebook corporativa fuera de casa. ¿Qué tengo que hacer y en qué plazo?
- **Con errores:** me robaron la notebok corporativa fuera de casa. que tengo que hacer y en que plazo
- **Corrección:** Me robaron la notebook corporativa fuera de casa. ¿Qué tengo que hacer y en qué plazo?
- **Alternativa:** Me sustrajeron la computadora portátil corporativa fuera de mi domicilio. ¿Qué debo hacer y dentro de qué plazo?

**Análisis de IA:** Conserva robo de notebook corporativa fuera del domicilio, acciones y plazo.

## IT03

Estado humano: confirmada.

- **Original:** ¿Qué longitud y vencimiento tienen las contraseñas de Google Workspace y puedo compartirlas por Slack?
- **Con errores:** que longitud y vencimiento tienen las contraseas de google workspace y puedo compartirlas por slack
- **Corrección:** ¿Qué longitud y vencimiento tienen las contraseñas de Google Workspace y puedo compartirlas por Slack?
- **Alternativa:** ¿Qué extensión y caducidad tienen las contraseñas de Google Workspace, y es posible compartirlas por Slack?

**Análisis de IA:** Conserva Google Workspace, vencimiento y compartir por Slack. En la alternativa, extensión es menos precisa que longitud, aunque el contexto de contraseñas mantiene la interpretación.

## IT04

Estado humano: confirmada.

- **Original:** ¿Cada cuánto se hacen backups de las bases productivas y cuánto tiempo se guardan?
- **Con errores:** cada cuanto se hacen bakcups de las bases productivas y cuanto tiempo se guardan
- **Corrección:** ¿Cada cuánto se hacen backups de las bases productivas y cuánto tiempo se guardan?
- **Alternativa:** ¿Con qué frecuencia se realizan copias de seguridad de las bases productivas y durante cuánto tiempo se conservan?

**Análisis de IA:** Conserva frecuencia de backups y retención de bases productivas.

## IT05

Estado humano: confirmada.

- **Original:** ¿Dónde reporto un incidente técnico crítico y cuál es el SLA de primera respuesta?
- **Con errores:** donde reporto un insidente tecnico critico y cual es el sla de primera respuesta
- **Corrección:** ¿Dónde reporto un incidente técnico crítico y cuál es el SLA de primera respuesta?
- **Alternativa:** ¿En qué lugar notifico un incidente técnico crítico y cuál es el SLA para la respuesta inicial?

**Análisis de IA:** Conserva criticidad, canal del incidente y SLA de primera respuesta.

## IT06

Estado humano: confirmada.

- **Original:** Cuando dejo Nubbix, ¿cuándo desactivan mis accesos y cuándo debo devolver el equipo?
- **Con errores:** cuando dejo nubbix, cuando desactivan mis acsesos y cuando debo devolver el equipo
- **Corrección:** Cuando dejo Nubbix, ¿cuándo desactivan mis accesos y cuándo debo devolver el equipo?
- **Alternativa:** Al salir de Nubbix, ¿cuándo inhabilitan mis accesos y cuándo tengo que devolver el equipo?

**Análisis de IA:** Conserva salida de Nubbix, baja de accesos y devolución del equipo.

## FI01

Estado humano: confirmada.

- **Original:** ¿Qué tope diario tienen las comidas corporativas en viajes y qué comprobantes necesito para rendirlas?
- **Con errores:** que tope diario tienen las comdias corporativas en viajes y que comprobantes necesito para rendirlas
- **Corrección:** ¿Qué tope diario tienen las comidas corporativas en viajes y qué comprobantes necesito para rendirlas?
- **Alternativa:** ¿Cuál es el límite diario para las comidas corporativas durante los viajes y qué justificantes necesito presentar para rendirlas?

**Análisis de IA:** Conserva tope diario de comidas corporativas en viajes y comprobantes.

## FI02

Estado humano: confirmada.

- **Original:** Si cargo mi reintegro el día 26, ¿en qué ciclo se procesa?
- **Con errores:** si cargo mi reintrego el dia 26, en que ciclo se procesa
- **Corrección:** Si cargo mi reintegro el día 26, ¿en qué ciclo se procesa?
- **Alternativa:** Si presento mi reintegro el día 26, ¿en qué período se tramita?

**Análisis de IA:** Conserva día 26 y ciclo de procesamiento.

## FI03

Estado humano: confirmada.

- **Original:** Quiero comprar una licencia SaaS de USD 1.000. ¿Quién debe aprobarla?
- **Con errores:** quiero comprar una lisencia saas de usd 1.000. quien debe aprobarla
- **Corrección:** Quiero comprar una licencia SaaS de USD 1.000. ¿Quién debe aprobarla?
- **Alternativa:** Quiero adquirir una licencia SaaS de USD 1.000. ¿Quién tiene que autorizarla?

**Análisis de IA:** Conserva licencia SaaS, USD 1.000 y autorización.

## FI04

Estado humano: confirmada.

- **Original:** ¿Qué necesito para una compra de software de USD 2.500?
- **Con errores:** que necesito para una compra de sofware de usd 2.500
- **Corrección:** ¿Qué necesito para una compra de software de USD 2.500?
- **Alternativa:** ¿Qué hace falta para realizar una compra de software de USD 2.500?

**Análisis de IA:** Conserva software y USD 2.500.

## FI05

Estado humano: confirmada.

- **Original:** ¿Cuándo se paga el sueldo y cuándo puedo descargar el recibo?
- **Con errores:** cuando se paga el sule do y cuando puedo descargar el recibo
- **Corrección:** ¿Cuándo se paga el sueldo y cuándo puedo descargar el recibo?
- **Alternativa:** ¿En qué fecha se abona el salario y cuándo puedo bajar el comprobante?

**Análisis de IA:** Conserva pago salarial y descarga del recibo. Comprobante es más amplio que recibo; revisar esa equivalencia en el contexto de salario.

## FI06

Estado humano: confirmada.

- **Original:** ¿Qué datos deben tener las facturas de proveedores y qué pasa si no coinciden con la orden de compra?
- **Con errores:** que datos deben tener las faturas de proveedores y que pasa si no coinciden con la orden de compra
- **Corrección:** ¿Qué datos deben tener las facturas de proveedores y qué pasa si no coinciden con la orden de compra?
- **Alternativa:** ¿Qué información deben incluir las facturas de proveedores y qué ocurre si no coinciden con la orden de compra?

**Análisis de IA:** Conserva datos de facturas de proveedores y la condición negativa de no coincidencia con la orden.

## MX01

Estado humano: confirmada.

- **Original:** ¿Qué gastos cubre el crédito anual de capacitación, cuál es su monto y cómo y cuándo rindo un curso?
- **Con errores:** que gastos cubre el credito anual de capasitacion, cual es su monto y como y cuando rindo un curso
- **Corrección:** ¿Qué gastos cubre el crédito anual de capacitación, cuál es su monto y cómo y cuándo rindo un curso?
- **Alternativa:** ¿Qué costos incluye el crédito anual de capacitación, de cuánto es y de qué manera y en qué momento rindo un curso?

**Análisis de IA:** Conserva cobertura del crédito anual, monto, procedimiento y plazo para rendir un curso.

## MX02

Estado humano: confirmada.

- **Original:** ¿Qué cubre el beneficio de capacitación y se reembolsa un curso que no tenga relación con mi función?
- **Con errores:** que cubre el beneficio de capasitacion y se reembolsa un curso que no tenga relacion con mi funcion
- **Corrección:** ¿Qué cubre el beneficio de capacitación y se reembolsa un curso que no tenga relación con mi función?
- **Alternativa:** ¿Qué incluye el beneficio de formación y se reintegra un curso que no esté vinculado con mi función?

**Análisis de IA:** Conserva cobertura y la negación: curso sin relación con la función.

## MX03

Estado humano: confirmada.

- **Original:** ¿De cuánto es el estipendio de home office y cuándo se paga el sueldo en el que se incluye?
- **Con errores:** de cuanto es el estipendyo de home office y cuando se paga el sule do en el que se incluye
- **Corrección:** ¿De cuánto es el estipendio de home office y cuándo se paga el sueldo en el que se incluye?
- **Alternativa:** ¿Cuál es el monto del beneficio de trabajo desde casa y cuándo se abona el salario en el que está incluido?

**Análisis de IA:** Conserva monto de home office y fecha de pago salarial que lo incluye.

## MX04

Estado humano: confirmada.

- **Original:** Quiero trabajar 20 días consecutivos desde otro país y conectarme desde un café. ¿Qué aprobaciones y medida de seguridad necesito?
- **Con errores:** quiero trabajar 20 dias consecutivos desde otro pais y conectarme desde un cafe. que aprovaciones y medida de seguridad necesito
- **Corrección:** Quiero trabajar 20 días consecutivos desde otro país y conectarme desde un café. ¿Qué aprobaciones y medidas de seguridad necesito?
- **Alternativa:** Quisiera desempeñarme durante 20 días seguidos desde otro país y conectarme desde una cafetería. ¿Qué autorizaciones y medidas de protección necesito?

**Análisis de IA:** Conserva 20 días consecutivos, otro país, café y autorizaciones. La corrección cambia medida a medidas: no afirma una cantidad, pero amplía levemente la formulación; revisar.

## MX05

Estado humano: confirmada.

- **Original:** Durante un viaje de trabajo falla mi equipo: ¿con quién coordino un reemplazo temporal y dónde y con qué comprobantes rindo los gastos asociados si corresponde reintegro?
- **Con errores:** durante un viaje de trabajo falla mi equipo: con quien coordino un remplaso temporal y donde y con que comprobantes rindo los gastos asociados si corresponde reintrego
- **Corrección:** Durante un viaje de trabajo, si falla mi equipo, ¿con quién coordino un reemplazo temporal y dónde y con qué comprobantes rindo los gastos asociados, si corresponde reintegro?
- **Alternativa:** Durante un viaje laboral, si se avería mi equipo, ¿con quién gestiono un sustituto temporal y dónde y mediante qué comprobantes declaro los gastos relacionados, si corresponde reintegro?

**Análisis de IA:** Conserva viaje laboral, falla, reemplazo temporal, dónde rendir, comprobantes y la condición si corresponde reintegro; no presupone cobertura.

## MX06

Estado humano: confirmada.

- **Original:** ¿Cuál es la presencialidad mínima y trabajar desde casa me impide cobrar el bono por desempeño?
- **Con errores:** cual es la presensialidad minima y trabajar desde casa me impide cobrar el bono por desempeño
- **Corrección:** ¿Cuál es la presencialidad mínima y trabajar desde casa me impide cobrar el bono por desempeño?
- **Alternativa:** ¿Cuál es la asistencia presencial mínima y trabajar desde el hogar me imposibilita cobrar el bono por desempeño?

**Análisis de IA:** Conserva mínimo presencial y si home office impide el bono por desempeño.
