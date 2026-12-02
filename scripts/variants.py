"""Variantes calculadas o redactadas por familias de ejercicios de práctica."""

from decimal import Decimal


def quantitative():
    for context, ev, pv, ac in (
        ("agenda clínica", 78, 90, 65), ("portal de becas", 90, 100, 120),
        ("inventario escolar", 54, 60, 45), ("aplicación de reparto", 84, 70, 105),
        ("mesa de ayuda", 104, 130, 80), ("catálogo de piezas", 144, 120, 180),
        ("sistema de compras", 96, 120, 80), ("plataforma de visitas", 126, 105, 140),
        ("registro de membresías", 63, 90, 70), ("archivo municipal", 132, 120, 110),
        ("plan de migración", 72, 80, 90), ("quioscos de transporte", 108, 120, 90),
    ):
        def ratio(a, b):
            return f"{Decimal(a) / Decimal(b):.2f}".replace(".", ",")

        prefix = f"En el proyecto de {context}, EV = {ev}, PV = {pv} y AC = {ac}, en miles de pesos."
        if ev * ev != pv * ac and ratio(ev, ac) != ratio(ev, pv) and ratio(ev, ac) != ratio(ac, ev) and ratio(ev, pv) != ratio(ac, ev):
            yield "4.1", ("Valor ganado · CPI", f"{prefix} ¿Cuál es el CPI, redondeado a dos decimales?",
                          ratio(ev, ac), ratio(ev, pv), ratio(ac, ev),
                          f"CPI = EV / AC = {ev} / {ac} ≈ {ratio(ev, ac)}. Relaciona el valor ganado con el gasto.")
        if len({ev - pv, ev - ac, pv - ev}) == 3:
            yield "4.1", ("Valor ganado · SV", f"{prefix} ¿Cuál es la variación de cronograma SV en miles de pesos?",
                          str(ev - pv), str(ev - ac), str(pv - ev),
                          f"SV = EV − PV = {ev} − {pv} = {ev - pv}. El resultado se expresa en las unidades del valor, no en días.")
    for context, start, end in (
        ("límite de asistentes a una sala", 4, 36), ("longitud de un identificador", 6, 20),
        ("cajas por envío", 2, 18), ("libros por solicitud", 1, 12),
        ("solicitudes por turno", 10, 45), ("temperatura admitida en grados", -10, 30),
        ("tamaño de una muestra", 12, 60), ("intentos de un procedimiento", 3, 15),
        ("número de reactivos de un bloque", 5, 50), ("minutos de reserva", 15, 90),
        ("puntos para una categoría", 20, 80), ("nivel de presión configurado", 30, 140),
    ):
        correct = [start - 1, start, start + 1, end - 1, end, end + 1]
        text = lambda numbers: ", ".join(map(str, numbers))
        yield "4.2", ("Análisis de límites",
                      f"Se valida {context}. Se aceptan enteros de {start} a {end}, inclusive. ¿Qué conjunto cubre ambos límites y sus dos vecinos respectivos?",
                      text(correct), text([start - 2, start, start + 1, end - 1, end, end + 2]),
                      text([start - 1, start, start + 2, end - 2, end, end + 1]),
                      f"El límite inferior aporta {text(correct[:3])}. El superior aporta {text(correct[3:])}.")

    for context, values, threshold in (
        ("entradas a un museo", (11, 7, 15, 3), 10),
        ("préstamos del mes", (4, 14, 6, 16), 8),
        ("pedidos del turno", (21, 12, 9, 17), 12),
        ("revisiones del equipo", (5, 3, 8, 9), 5),
        ("paquetes de una ruta", (32, 20, 12, 15), 15),
        ("citas de una clínica", (28, 12, 16, 8), 12),
        ("registros de un sensor", (18, 7, 11, 6), 7),
        ("incidencias de soporte", (4, 10, 14, 6), 10),
        ("temperaturas de un horno", (22, 30, 19, 23), 21),
        ("solicitudes de un área", (8, 1, 13, 9), 8),
        ("expedientes de una mesa", (11, 6, 17, 4), 6),
        ("asistencias de un taller", (2, 18, 11, 14), 10),
    ):
        accepted = [n for n in values if n >= threshold]
        result = sum(accepted)
        yield "3.1", ("Python · comprensión y suma",
                      f"Para {context}, Python recibe datos = {list(values)}. ¿Qué devuelve sum(x for x in datos if x >= {threshold})?",
                      str(result), str(sum(values)), str(len(accepted)),
                      f"El filtro deja {accepted}. Sumarlos da {result}.", "python")
        yield "3.2", ("Transformación funcional",
                      f"El registro de {context} contiene {list(values)}. ¿Qué lista resulta al duplicar cada elemento menor que {threshold} y mantener el orden original de los seleccionados?",
                      str([n * 2 for n in values if n < threshold]),
                      str([n * 2 for n in values if n >= threshold]), str([n for n in values if n < threshold]),
                      "Se filtran primero los elementos estrictamente menores que el umbral. Después se transforma cada elemento conservado.")
        yield "3.4", ("SQL · COUNT y NULL",
                      f"El grupo «{context}» contiene valores {values[0]}, NULL, {values[1]}, NULL y {values[2]} en la columna total. ¿Qué devuelve COUNT(total)?",
                      "3", "5", "2", "COUNT(columna) cuenta valores distintos de NULL. COUNT(*) contaría las cinco filas.", "sql")


def requirements():
    for product, action, attribute, constraint in (
        ("portal de biblioteca", "renovar un préstamo", "responder en 200 ms", "usar el proveedor de identidad contratado"),
        ("servicio de turnos", "reasignar una cita", "seguir activo el 99,9 % del mes", "integrarse mediante el protocolo institucional"),
        ("sistema de alquiler", "extender una reserva", "recuperar operaciones en diez minutos", "funcionar en la red privada vigente"),
        ("archivo vecinal", "descargar un documento", "atender 800 consultas simultáneas", "emplear el gestor fijado por el contrato"),
        ("comedor escolar", "activar un cupón", "permitir completar la primera compra sin ayuda en dos minutos", "usar las tabletas disponibles"),
        ("plataforma deportiva", "cancelar una inscripción", "conservar servicio si falla una instancia", "autenticarse con las credenciales institucionales"),
        ("quiosco de museo", "imprimir una entrada", "calcular la tarifa en menos de 150 ms", "ejecutarse en lectores de tarjetas de un modelo fijado"),
        ("sistema de prácticas", "adjuntar una constancia", "sincronizar cambios como máximo cada minuto", "desplegarse en el entorno de nube designado"),
    ):
        yield "1.1", ("Función y restricciones", f"El {product} define tres condiciones. ¿Cuál describe una función de negocio?",
                      f"Permitir {action}", f"El servicio debe {attribute}", f"El producto debe {constraint}",
                      f"La persona puede {action}. Las otras opciones expresan un objetivo de calidad y una condición técnica.")

    for domain, disagreement, role in (
        ("un hospital", "orden de atención de urgencias", "recepción"),
        ("un mercado", "condiciones para reservar puestos", "administración de espacios"),
        ("una universidad", "reglas de reinscripción", "control escolar"),
        ("una cooperativa", "fecha de corte de aportaciones", "tesorería"),
        ("un centro deportivo", "devoluciones de cuotas", "encargados de inscripciones"),
        ("una editorial", "reglas de retiro de una publicación", "responsables editoriales"),
        ("un taller", "criterios para reconocer una garantía", "servicio a clientes"),
        ("una biblioteca", "plazos de renovación de préstamos", "personal de circulación"),
    ):
        yield "1.2", ("Validación con interesados",
                      f"En {domain}, {role} y supervisión describen de forma diferente el proceso de {disagreement}. ¿Cómo obtener una regla acordada y verificable?",
                      "Contrastar casos reales con ambos grupos y acordar ejemplos aceptados y rechazados",
                      "Recopilar por separado respuestas abiertas y aceptar la más antigua",
                      "Observar un único turno y convertir ese caso directamente en la política",
                      "Los escenarios permiten discutir el límite de la regla y obtener criterios que ambos grupos pueden verificar.")
        yield "1.3", ("Identificación y trazabilidad",
                      f"Tras cambiar {disagreement} en {domain}, se debe ubicar el criterio de aceptación afectado. ¿Qué registro lo permite?",
                      "Enlace entre el identificador versionado de la regla y los casos de aceptación",
                      "Cronograma de las entrevistas realizadas con los grupos",
                      "Conteo agregado de aprobaciones por versión sin identificadores de requisitos",
                      "El vínculo remontable de regla a prueba delimita el impacto del cambio.")


def writing():
    for noun, correct, wrong_singular, wrong_plural in (
        ("Las entrevistas de seguimiento", "fueron grabadas", "fue grabadas", "fueron grabada"),
        ("Los instrumentos del estudio", "quedaron calibrados", "quedó calibrados", "quedaron calibrado"),
        ("Las transcripciones de las sesiones", "fueron actualizadas", "fue actualizadas", "fueron actualizado"),
        ("Los registros de temperatura", "fueron verificados", "fue verificados", "fueron verificado"),
        ("Las tablas de resultados", "quedaron revisadas", "quedó revisadas", "quedaron revisado"),
        ("Los datos de la encuesta", "fueron clasificados", "fue clasificados", "fueron clasificado"),
        ("Las conclusiones del informe", "fueron discutidas", "fue discutidas", "fueron discutido"),
        ("Los cálculos del anexo", "fueron reproducidos", "fue reproducidos", "fueron reproducido"),
        ("Las observaciones del piloto", "quedaron documentadas", "quedó documentadas", "quedaron documentado"),
        ("Los respaldos del experimento", "fueron resguardados", "fue resguardados", "fueron resguardado"),
        ("Las fuentes de la revisión", "fueron catalogadas", "fue catalogadas", "fueron catalogado"),
        ("Los gastos de la campaña", "quedaron conciliados", "quedó conciliados", "quedaron conciliada"),
    ):
        yield "R.1", ("Concordancia", f"Complete la frase de un informe con la opción adecuada. «{noun} ___».",
                      correct, wrong_singular, wrong_plural,
                      f"El sujeto es plural y el verbo se conjuga en plural. El adjetivo o participio también concuerda con el sujeto: «{correct}».",
                      "", "completamiento")
    for place, day, hour, act in (
        ("biblioteca", "lunes", "15:00", "préstamo de libros"),
        ("recepción del archivo", "martes", "12:00", "recepción de solicitudes"),
        ("centro cultural", "miércoles", "17:00", "registro al taller"),
        ("oficina de movilidad", "jueves", "13:00", "renovación de tarjetas"),
        ("galería", "viernes", "19:00", "visita guiada"),
        ("casa de cultura", "sábado", "10:00", "entrega de constancias"),
        ("centro de conservación", "domingo", "16:00", "recepción de donaciones"),
        ("módulo del parque", "martes", "08:00", "préstamo de bicicletas"),
        ("centro vecinal", "miércoles", "11:00", "apertura del padrón"),
        ("foro comunitario", "lunes", "18:00", "consulta pública"),
        ("auditorio", "jueves", "09:00", "recepción de propuestas"),
        ("oficina regional", "viernes", "14:00", "registro de participantes"),
    ):
        event = act.capitalize()
        yield "R.2", ("Adecuación al destinatario",
                      f"Se publicará en la entrada un aviso sobre {act} en {place}. El servicio empieza el {day} a las {hour}. ¿Qué texto comunica todos los datos esenciales?",
                      f"{event} en {place} a partir del {day} a las {hour}.",
                      f"{event} en {place} a partir de las {hour}. Consulte el día más adelante.",
                      f"La atención en {place} comienza el {day} a las {hour}.",
                      "La primera versión identifica la actividad, el lugar, el día y la hora. Las otras omiten la fecha o el propósito.")


def variants():
    yield from quantitative()
    yield from requirements()
    yield from writing()
