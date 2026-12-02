"""Consulta el índice privado de los PDF aportados en este equipo."""

from contextlib import closing
import re
import sqlite3

from .paths import profile_dir


INDEX = profile_dir() / "material-local.sqlite3"

KEYWORDS = {
    "1.1": "requerimiento funcional|requisito funcional|no funcional|atributo de calidad|regla de negocio|restricción",
    "1.2": "elicitación|priorización|prototip|entrevista|stakeholder|interesados|validación de requisitos",
    "1.3": "trazabilidad|casos de uso|requerimientos de software|requisitos de software|especificación|historias de usuario",
    "2.1": "arquitectura|microservicio|arquitectónico|patrón arquitectónico|capas",
    "2.2": "patrones de diseño|acoplamiento|cohesión|normalización|clave foránea|diagrama de clases|cardinalidad",
    "2.3": "usabilidad|accesibilidad|diseño de interfaz|interfaz de usuario|prototipo de interfaz",
    "3.1": "lenguaje de programación|lenguajes de desarrollo|python|javascript|tipado",
    "3.2": "paradigma|programación funcional|orientada a objetos|polimorfismo|encapsulamiento|recursión",
    "3.3": "control de versiones|integración continua|depuración|\bgit\b|entorno de desarrollo",
    "3.4": "\bsql\b|gestión de datos|transacción|base de datos|replicación",
    "3.5": "plataformas de desarrollo|contenedor|kubernetes|servidor|despliegue",
    "4.1": "ruta crítica|holgura|valor ganado|gestión de riesgo|cronograma|gestión de costos",
    "4.2": "pruebas|calidad de software|calidad del software|istqb|verificación|aseguramiento de calidad",
    "4.3": "cascada|scrum|kanban|espiral|metodología|extreme programming",
    "L.1": "comprensión lectora|ámbito de estudio|reseña|artículo de investigación",
    "L.2": "ámbito literario|comprensión lectora|cuento|ensayo literario",
    "L.3": "participación social|convocatoria|nota informativa",
    "R.1": "redacción indirecta|concordancia|puntuación|ámbito de estudio",
    "R.2": "redacción indirecta|ortografía|participación social|conector",
}


def find_pages(query, topic=None, limit=150, database=INDEX):
    """Devuelve referencias y extractos, incluidos folios gráficos si se lista todo."""
    if not database.exists():
        return []
    tokens = re.findall(r"[^\W_]+", query, flags=re.UNICODE)
    parameters = []
    conditions = []
    if tokens:
        conditions.append("page_fts MATCH ?")
        parameters.append(" AND ".join(f'"{token}"*' for token in tokens[:16]))
    if topic:
        conditions.append("EXISTS (SELECT 1 FROM page_topic pt WHERE pt.page_id = p.id AND pt.topic = ?)")
        parameters.append(topic)
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    snippet = "snippet(page_fts, 0, '', '', ' … ', 25)" if tokens else "substr(p.body, 1, 235)"
    join = "JOIN page_fts ON page_fts.rowid = p.id" if tokens else ""
    order = "bm25(page_fts), " if tokens else ""
    sql = f"""
        SELECT d.title, d.path, p.number, {snippet} AS excerpt
        FROM page p JOIN material d ON d.id = p.material_id {join}
        {where} ORDER BY {order} d.title, p.number LIMIT ?
    """
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as db:
        return db.execute(sql, (*parameters, limit)).fetchall()


def index_size(database=INDEX):
    if not database.exists():
        return None
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as db:
        return db.execute("SELECT (SELECT count(*) FROM input_file), count(*) FROM page").fetchone()
