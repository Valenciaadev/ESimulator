from pathlib import Path


DATA = Path(__file__).with_name("data")
DATABASE = DATA / "banco.sqlite3"

AREAS = {
    "1": "Análisis de sistemas de software",
    "2": "Diseño de sistemas de software",
    "3": "Desarrollo de sistemas de software",
    "4": "Gestión de proyectos de software",
    "L": "Comprensión lectora",
    "R": "Redacción indirecta",
}

# Código, área, subárea, cupo y referencia técnica predeterminada.
TOPICS = (
    ("1.1", "1", "Tipos de requerimientos", 12, "ireb"),
    ("1.2", "1", "Obtención, análisis, priorización y validación", 9, "ireb"),
    ("1.3", "1", "Documentación de requerimientos", 10, "ireb"),
    ("2.1", "2", "Diseño arquitectónico", 10, "swebok"),
    ("2.2", "2", "Módulos, componentes y datos", 16, "swebok"),
    ("2.3", "2", "Diseño de interfaces", 7, "wcag"),
    ("3.1", "3", "Lenguajes de desarrollo", 10, "swebok"),
    ("3.2", "3", "Paradigmas de programación", 10, "swebok"),
    ("3.3", "3", "Entornos de desarrollo", 10, "swebok"),
    ("3.4", "3", "Gestión de datos", 9, "sql"),
    ("3.5", "3", "Plataformas de desarrollo", 10, "swebok"),
    ("4.1", "4", "Tiempos, costos, personas y riesgo", 8, "pmi"),
    ("4.2", "4", "Calidad de software", 10, "istqb"),
    ("4.3", "4", "Metodologías de desarrollo", 12, "swebok"),
    ("L.1", "L", "Lectura en el ámbito de estudio", 12, "egel"),
    ("L.2", "L", "Lectura en el ámbito literario", 12, "egel"),
    ("L.3", "L", "Lectura en la participación social", 6, "egel"),
    ("R.1", "R", "Redacción en el ámbito de estudio", 15, "rae"),
    ("R.2", "R", "Redacción en la participación social", 15, "rae"),
)

SOURCES = {
    "egel": ("Ceneval · Guía ISOFT, diciembre de 2026", "https://online.flippingbook.com/view/916160717/"),
    "egel21": ("Ceneval · Guía ISOFT 2021", "https://ceneval.edu.mx/wp-content/uploads/2021/07/EX_GUIA_EGEL_PLUS_ISOFT.pdf"),
    "egel23": ("Ceneval · Guía ISOFT 2023", "https://ceneval.edu.mx/wp-content/uploads/2023/01/GUIA-EGEL-ISOFT.pdf"),
    "egel26": ("Ceneval · Guía ISOFT, julio de 2026", "https://www.uv.mx/escolar/egelnacional-2026-II/pdf/pe/GUIA-EGEL-ISOFT.pdf"),
    "swebok": ("IEEE Computer Society · SWEBOK 4.0a", "https://www.computer.org/education/bodies-of-knowledge/software-engineering"),
    "ireb": ("IREB · Material de referencia de requisitos", "https://cpre.ireb.org/en/downloads-and-resources/downloads"),
    "uml": ("OMG · UML 2.5.1", "https://www.omg.org/spec/UML/2.5.1"),
    "wcag": ("W3C · WCAG 2.2", "https://www.w3.org/TR/WCAG22/"),
    "sql": ("PostgreSQL · Documentación SQL", "https://www.postgresql.org/docs/current/sql.html"),
    "git": ("Git · Documentación de referencia", "https://git-scm.com/docs"),
    "python": ("Python · Referencia del lenguaje", "https://docs.python.org/3/reference/"),
    "js": ("ECMA International · ECMAScript", "https://tc39.es/ecma262/"),
    "pmi": ("PMI · Guía del PMBOK", "https://www.pmi.org/standards/pmbok"),
    "istqb": ("ISTQB · Syllabus CTFL 4.0.1", "https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf"),
    "iso": ("ISO/IEC 25010:2023 · Calidad del producto", "https://www.iso.org/standard/78176.html"),
    "scrum": ("Schwaber y Sutherland · Guía Scrum 2020", "https://scrumguides.org/scrum-guide.html"),
    "rae": ("RAE y ASALE · Diccionario panhispánico de dudas", "https://www.rae.es/dpd/"),
    "k8s": ("Kubernetes · Conceptos", "https://kubernetes.io/docs/concepts/"),
}
