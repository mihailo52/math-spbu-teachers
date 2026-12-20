let teachersData = [];

// Стоп-слова (неинформативные слова в названиях публикаций)
const STOP_WORDS = new Set([
    "и", "в", "на", "по", "для", "от", "до", "из", "к", "у", "о", "а", "но", "или", "ни", "не", "что", "как", "так", "это", "то", "же", "ли", "бы", "быть", "был", "была", "было", "были", "есть", "нет", "да", "уже", "еще", "ещё", "только", "также", "такой", "такая", "такое", "такие", "этот", "эта", "эти", "тот", "та", "те", "свой", "свои", "своя", "своё", "его", "её", "их", "мы", "вы", "он", "она", "они", "при", "без", "над", "под", "за", "через", "между", "перед", "после", "около", "против", "среди", "вместе", "внутри", "во", "об", "со", "с",
    "the", "of", "and", "to", "in", "for", "on", "with", "at", "by", "from", "as", "an", "a", "is", "are", "was", "were", "be", "been", "being", "have", "has", "had", "do", "does", "did", "will", "would", "could", "should", "may", "might", "can", "shall", "must", "not", "or", "but", "if", "then", "than", "that", "this", "these", "those", "it", "its", "he", "she", "they", "we", "you", "i", "me", "him", "her", "us", "them", "my", "your", "his", "her", "its", "our", "their", "some", "any", "all", "each", "every", "both", "few", "more", "most", "other", "such", "no", "nor", "only", "own", "same", "so", "too", "very", "just", "about", "above", "after", "again", "against", "before", "between", "during", "through", "under", "until", "while", "where", "when", "why", "how", "what", "which", "who", "whom", "whose",
    // Технические/IT-слова, которые не относятся к математике
    "windows", "azure", "pack", "library", "integration", "enterprise", "aspect", "net", "acoustic", "emission", "software", "hardware", "system", "computer", "network", "web", "internet", "cloud", "server", "database", "data", "file", "files", "application", "applications", "program", "programs", "code", "script", "website", "webpage", "online", "digital", "electronic", "computer", "computing", "technology", "technologies", "technique", "techniques", "tool", "tools", "framework", "platform", "platforms", "device", "devices", "mobile", "app", "apps", "desktop", "laptop", "server", "servers", "client", "clients", "user", "users", "admin", "access", "login", "password", "security", "secure", "safe", "protection", "protect", "safe", "safety", "risk", "risk", "error", "errors", "bug", "bugs", "fix", "fixes", "update", "updates", "version", "versions", "install", "installation", "uninstall", "remove", "delete", "delete", "create", "edit", "modify", "change", "view", "show", "hide", "display", "print", "save", "load", "open", "close", "start", "stop", "run", "execute", "build", "compile", "debug", "test", "testing", "deploy", "deployment", "config", "configuration", "setting", "settings", "option", "options", "preference", "preferences", "menu", "menus", "button", "buttons", "icon", "icons", "image", "images", "photo", "photos", "picture", "pictures", "video", "videos", "audio", "sound", "music", "media", "stream", "streaming", "download", "upload", "share", "sharing", "send", "receive", "message", "messages", "email", "mail", "notification", "notifications", "alert", "alerts", "warning", "warnings", "info", "information", "details", "detail", "help", "support", "contact", "about", "terms", "privacy", "policy", "legal", "license", "copyright", "trademark", "patent", "research", "study", "studies", "paper", "papers", "article", "articles", "journal", "journals", "conference", "conferences", "workshop", "workshops", "seminar", "seminars", "symposium", "symposiums", "lecture", "lectures", "presentation", "presentations", "report", "reports", "review", "reviews", "analysis", "analyses", "evaluation", "evaluations", "assessment", "assessments", "survey", "surveys", "questionnaire", "questionnaires", "interview", "interviews", "experiment", "experiments", "trial", "trials", "test", "tests", "procedure", "procedures", "method", "methods", "methodology", "methodologies", "approach", "approaches", "technique", "techniques", "strategy", "strategies", "plan", "plans", "project", "projects", "program", "programs", "initiative", "initiatives", "campaign", "campaigns", "effort", "efforts", "action", "actions", "activity", "activities", "operation", "operations", "process", "processes", "procedure", "procedures", "workflow", "workflows", "pipeline", "pipelines", "task", "tasks", "job", "jobs", "role", "roles", "function", "functions", "feature", "features", "capability", "capabilities", "performance", "quality", "quantity", "amount", "number", "numbers", "count", "counts", "total", "sum", "average", "mean", "median", "mode", "range", "variance", "deviation", "distribution", "probability", "statistics", "statistic", "statistical", "statistically", "data", "dataset", "datasets", "sample", "samples", "population", "populations", "parameter", "parameters", "variable", "variables", "constant", "constants", "coefficient", "coefficients", "formula", "formulas", "equation", "equations", "expression", "expressions", "calculation", "calculations", "computation", "computations", "algorithm", "algorithms", "model", "models", "modeling", "simulation", "simulations", "prediction", "predictions", "forecast", "forecasts", "estimate", "estimates", "approximation", "approximations", "solution", "solutions", "result", "results", "outcome", "outcomes", "finding", "findings", "discovery", "discoveries", "insight", "insights", "observation", "observations", "measurement", "measurements", "metric", "metrics", "indicator", "indicators", "index", "indices", "score", "scores", "rating", "ratings", "rank", "ranks", "ranking", "rankings", "level", "levels", "grade", "grades", "class", "classes", "category", "categories", "type", "types", "kind", "kinds", "sort", "sorts", "group", "groups", "set", "sets", "collection", "collections", "series", "sequence", "sequences", "list", "lists", "array", "arrays", "matrix", "matrices", "vector", "vectors", "tensor", "tensors", "graph", "graphs", "tree", "trees", "node", "nodes", "edge", "edges", "path", "paths", "cycle", "cycles", "loop", "loops", "ring", "rings", "field", "fields", "space", "spaces", "dimension", "dimensions", "coordinate", "coordinates", "point", "points", "line", "lines", "curve", "curves", "surface", "surfaces", "shape", "shapes", "figure", "figures", "geometry", "geometric", "geometrically", "topology", "topological", "topologically", "algebra", "algebraic", "algebraically", "analysis", "analytic", "analytical", "analytically", "calculus", "integral", "integrals", "derivative", "derivatives", "limit", "limits", "continuity", "continuous", "continuously", "differentiable", "differentiation", "integration", "series", "sequence", "sequences", "convergence", "divergence", "function", "functional", "functionally", "mapping", "mappings", "transformation", "transformations", "operator", "operators", "theorem", "theorems", "lemma", "lemmas", "proof", "proofs", "proposition", "propositions", "corollary", "corollaries", "conjecture", "conjectures", "hypothesis", "hypotheses", "axiom", "axioms", "definition", "definitions", "property", "properties", "characteristic", "characteristics", "attribute", "attributes", "feature", "features", "aspect", "aspects", "element", "elements", "component", "components", "part", "parts", "piece", "pieces", "section", "sections", "chapter", "chapters", "part", "parts", "volume", "volumes", "issue", "issues", "page", "pages", "line", "lines", "word", "words", "term", "terms", "concept", "concepts", "idea", "ideas", "notion", "notions", "theory", "theories", "principle", "principles", "rule", "rules", "law", "laws", "standard", "standards", "norm", "norms", "criterion", "criteria", "measure", "measures", "assessment", "evaluation", "judgment", "judgments", "opinion", "opinions", "view", "views", "perspective", "perspectives", "angle", "angles", "side", "sides", "position", "positions", "location", "locations", "place", "places", "area", "areas", "region", "regions", "zone", "zones", "district", "districts", "sector", "sectors", "domain", "domains", "sphere", "spheres", "field", "fields", "branch", "branches", "discipline", "disciplines", "subject", "subjects", "topic", "topics", "theme", "themes", "issue", "issues", "problem", "problems", "question", "questions", "matter", "matters", "affair", "affairs", "case", "cases", "instance", "instances", "example", "examples", "sample", "samples", "specimen", "specimens", "model", "models", "pattern", "patterns", "template", "templates", "format", "formats", "style", "styles", "design", "designs", "layout", "layouts", "structure", "structures", "organization", "organizations", "arrangement", "arrangements", "system", "systems", "order", "orders", "method", "methods", "way", "ways", "means", "manner", "manners", "mode", "modes", "form", "forms", "type", "types", "kind", "kinds", "sort", "sorts", "category", "categories", "class", "classes", "group", "groups", "set", "sets", "series", "series", "collection", "collections", "family", "families", "series", "series", "chain", "chains", "network", "networks", "web", "webs", "grid", "grids", "matrix", "matrices", "array", "arrays", "table", "tables", "list", "lists", "directory", "directories", "catalog", "catalogs", "index", "indices", "register", "registers", "record", "records", "log", "logs", "file", "files", "document", "documents", "paper", "papers", "report", "reports", "article", "articles", "essay", "essays", "thesis", "theses", "dissertation", "dissertations", "paper", "papers", "study", "studies", "research", "researches", "investigation", "investigations", "inquiry", "inquiries", "examination", "examinations", "inspection", "inspections", "review", "reviews", "survey", "surveys", "poll", "polls", "questionnaire", "questionnaires", "interview", "interviews", "test", "tests", "exam", "exams", "quiz", "quizzes", "assessment", "assessments", "evaluation", "evaluations", "appraisal", "appraisals", "judgment", "judgments", "critique", "critiques", "commentary", "commentaries", "annotation", "annotations", "note", "notes", "remark", "remarks", "observation", "observations", "comment", "comments", "statement", "statements", "declaration", "declarations", "announcement", "announcements", "notice", "notices", "notification", "notifications", "message", "messages", "communication", "communications", "correspondence", "letter", "letters", "email", "emails", "memo", "memos", "report", "reports", "brief", "briefs", "summary", "summaries", "abstract", "abstracts", "synopsis", "synopses", "outline", "outlines", "draft", "drafts", "version", "versions", "edition", "editions", "copy", "copies", "replica", "replicas", "duplicate", "duplicates", "original", "originals", "source", "sources", "reference", "references", "citation", "citations", "bibliography", "bibliographies", "footnote", "footnotes", "endnote", "endnotes", "appendix", "appendices", "supplement", "supplements", "attachment", "attachments", "enclosure", "enclosures", "addendum", "addenda", "annex", "annexes", "schedule", "schedules", "agenda", "agendas", "program", "programs", "plan", "plans", "itinerary", "itineraries", "timeline", "timelines", "calendar", "calendars", "diary", "diaries", "journal", "journals", "log", "logs", "record", "records", "register", "registers", "account", "accounts", "statement", "statements", "report", "reports", "review", "reviews", "assessment", "assessments", "evaluation", "evaluations", "appraisal", "appraisals", "audit", "audits", "inspection", "inspections", "examination", "examinations", "test", "tests", "trial", "trials", "experiment", "experiments", "study", "studies", "research", "researches", "investigation", "investigations", "analysis", "analyses", "survey", "surveys", "poll", "polls", "questionnaire", "questionnaires", "interview", "interviews", "census", "censuses", "canvass", "canvasses", "solicitation", "solicitations", "request", "requests", "demand", "demands", "application", "applications", "petition", "petitions", "appeal", "appeals", "plea", "pleas", "motion", "motions", "suit", "suits", "case", "cases", "action", "actions", "proceeding", "proceedings", "litigation", "litigations", "lawsuit", "lawsuits", "trial", "trials", "hearing", "hearings", "session", "sessions", "meeting", "meetings", "conference", "conferences", "convention", "conventions", "summit", "summits", "assembly", "assemblies", "gathering", "gatherings", "congress", "congresses", "symposium", "symposiums", "seminar", "seminars", "workshop", "workshops", "forum", "forums", "panel", "panels", "roundtable", "roundtables", "colloquium", "colloquiums", "convocation", "convocations", "ceremony", "ceremonies", "celebration", "celebrations", "festival", "festivals", "event", "events", "occasion", "occasions", "function", "functions", "party", "parties", "reception", "receptions", "banquet", "banquets", "dinner", "dinners", "lunch", "lunches", "breakfast", "breakfasts", "coffee", "teas", "drinks", "beverages", "food", "meal", "meals", "cuisine", "cuisines", "recipe", "recipes", "dish", "dishes", "menu", "menus", "course", "courses", "serving", "servings", "portion", "portions", "serving", "servings", "plate", "plates", "bowl", "bowls", "cup", "cups", "glass", "glasses", "bottle", "bottles", "can", "cans", "jar", "jars", "box", "boxes", "bag", "bags", "package", "packages", "parcel", "parcels", "container", "containers", "tank", "tanks", "drum", "drums", "barrel", "barrels", "crate", "crates", "carton", "cartons", "bag", "bags", "sack", "sacks", "pouch", "pouches", "wrap", "wraps", "cover", "covers", "case", "cases", "shell", "shells", "skin", "skins", "rind", "rinds", "peel", "peels", "husk", "husks", "pod", "pods", "seed", "seeds", "nut", "nuts", "berry", "berries", "fruit", "fruits", "vegetable", "vegetables", "grain", "grains", "seed", "seeds", "bean", "beans", "pea", "peas", "corn", "rice", "wheat", "oats", "barley", "rye", "millet", "quinoa", "flour", "meal", "starch", "sugar", "salt", "spice", "spices", "herb", "herbs", "salt", "pepper", "oil", "oils", "vinegar", "vinegars", "sauce", "sauces", "condiment", "condiments", "seasoning", "seasonings", "flavor", "flavors", "taste", "tastes", "smell", "smells", "scent", "scents", "aroma", "aromas", "fragrance", "fragrances", "perfume", "perfumes", "cologne", "colognes", "lotion", "lotions", "cream", "creams", "oil", "oils", "soap", "soaps", "shampoo", "shampoos", "conditioner", "conditioners", "toothpaste", "toothpastes", "brush", "brushes", "comb", "combs", "razor", "razors", "scissors", "knife", "knives", "fork", "forks", "spoon", "spoons", "plate", "plates", "bowl", "bowls", "cup", "cups", "glass", "glasses", "mug", "mugs", "pot", "pots", "pan", "pans", "kettle", "kettles", "oven", "ovens", "stove", "stoves", "fridge", "fridges", "freezer", "freezers", "dishwasher", "dishwashers", "washer", "washers", "dryer", "dryers", "vacuum", "vacuums", "cleaner", "cleaners", "iron", "irons", "fan", "fans", "heater", "heaters", "air", "conditioner", "conditioners", "light", "lights", "lamp", "lamps", "bulb", "bulbs", "candle", "candles", "battery", "batteries", "charger", "chargers", "cable", "cables", "wire", "wires", "cord", "cords", "plug", "plugs", "socket", "sockets", "switch", "switches", "button", "buttons", "knob", "knobs", "lever", "levers", "handle", "handles", "door", "doors", "window", "windows", "wall", "walls", "floor", "floors", "ceiling", "ceilings", "roof", "roofs", "house", "houses", "home", "homes", "building", "buildings", "apartment", "apartments", "room", "rooms", "office", "offices", "school", "schools", "university", "universities", "college", "colleges", "hospital", "hospitals", "clinic", "clinics", "hotel", "hotels", "restaurant", "restaurants", "store", "stores", "shop", "shops", "market", "markets", "mall", "malls", "bank", "banks", "post", "office", "offices", "station", "stations", "airport", "airports", "port", "ports", "dock", "docks", "wharf", "wharfs", "terminal", "terminals", "garage", "garages", "parking", "parkings", "lot", "lots", "space", "spaces", "street", "streets", "road", "roads", "avenue", "avenues", "lane", "lanes", "drive", "drives", "court", "courts", "place", "places", "terrace", "terraces", "park", "parks", "garden", "gardens", "forest", "forests", "wood", "woods", "tree", "trees", "plant", "plants", "flower", "flowers", "grass", "grasses", "weed", "weeds", "bush", "bushes", "shrub", "shrubs", "vine", "vines", "crop", "crops", "farm", "farms", "field", "fields", "pasture", "pastures", "meadow", "meadows", "range", "ranges", "plain", "plains", "valley", "valleys", "hill", "hills", "mountain", "mountains", "peak", "peaks", "ridge", "ridges", "cliff", "cliffs", "canyon", "canyons", "cave", "caves", "island", "islands", "continent", "continents", "country", "countries", "state", "states", "province", "provinces", "region", "regions", "district", "districts", "county", "counties", "city", "cities", "town", "towns", "village", "villages", "community", "communities", "neighborhood", "neighborhoods", "area", "areas", "zone", "zones", "sector", "sectors", "quarter", "quarters", "block", "blocks", "square", "squares", "plaza", "plazas", "court", "courts", "lane", "lanes", "alley", "alleys", "path", "paths", "trail", "trails", "track", "tracks", "route", "routes", "way", "ways", "road", "roads", "street", "streets", "highway", "highways", "freeway", "freeways", "expressway", "expressways", "motorway", "motorways", "turnpike", "turnpikes", "parkway", "parkways", "boulevard", "boulevards", "drive", "drives", "court", "courts", "place", "places", "terrace", "terraces", "circle", "circles", "loop", "loops", "ring", "rings", "arc", "arcs", "curve", "curves", "line", "lines", "point", "points", "edge", "edges", "corner", "corners", "side", "sides", "top", "tops", "bottom", "bottoms", "front", "fronts", "back", "backs", "left", "right", "center", "middle", "inside", "outside", "above", "below", "over", "under", "near", "far", "close", "distant", "here", "there", "where", "when", "why", "how", "what", "who", "which", "whose", "whom", "this", "that", "these", "those", "here", "there", "now", "then", "today", "tomorrow", "yesterday", "morning", "afternoon", "evening", "night", "day", "week", "month", "year", "decade", "century", "millennium", "time", "moment", "minute", "hour", "second", "week", "month", "year", "season", "spring", "summer", "autumn", "winter", "january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "weekend", "holiday", "holidays", "vacation", "vacations", "break", "breaks", "leave", "leaves", "time", "period", "periods", "duration", "durations", "length", "lengths", "width", "widths", "height", "heights", "depth", "depths", "size", "sizes", "scale", "scales", "dimension", "dimensions", "measure", "measures", "measurement", "measurements", "weight", "weights", "mass", "masses", "volume", "volumes", "area", "areas", "distance", "distances", "speed", "speeds", "velocity", "velocities", "acceleration", "accelerations", "force", "forces", "energy", "energies", "power", "powers", "pressure", "pressures", "temperature", "temperatures", "heat", "heats", "cold", "colds", "light", "lights", "sound", "sounds", "color", "colors", "colour", "colours", "shape", "shapes", "form", "forms", "pattern", "patterns", "design", "designs", "style", "styles", "texture", "textures", "material", "materials", "substance", "substances", "matter", "matters", "element", "elements", "compound", "compounds", "mixture", "mixtures", "solution", "solutions", "alloy", "alloys", "metal", "metals", "mineral", "minerals", "rock", "rocks", "stone", "stones", "gem", "gems", "diamond", "diamonds", "gold", "silver", "copper", "iron", "steel", "aluminum", "aluminium", "tin", "lead", "zinc", "nickel", "platinum", "titanium", "brass", "bronze", "carbon", "hydrogen", "oxygen", "nitrogen", "helium", "neon", "argon", "krypton", "xenon", "radon", "fluorine", "chlorine", "bromine", "iodine", "sulfur", "phosphorus", "sodium", "potassium", "calcium", "magnesium", "barium", "strontium", "lithium", "rubidium", "cesium", "francium", "beryllium", "boron", "aluminum", "gallium", "indium", "thallium", "germanium", "arsenic", "selenium", "tellurium", "polonium", "astatine", "radon", "niobium", "molybdenum", "technetium", "ruthenium", "rhodium", "palladium", "silver", "cadmium", "indium", "tin", "antimony", "tellurium", "iodine", "xenon", "cesium", "barium", "lanthanum", "cerium", "praseodymium", "neodymium", "promethium", "samarium", "europium", "gadolinium", "terbium", "dysprosium", "holmium", "erbium", "thulium", "ytterbium", "lutetium", "hafnium", "tantalum", "tungsten", "rhenium", "osmium", "iridium", "platinum", "gold", "mercury", "thallium", "lead", "bismuth", "polonium", "astatine", "radon", "francium", "radium", "actinium", "thorium", "protactinium", "uranium", "neptunium", "plutonium", "americium", "curium", "berkelium", "californium", "einsteinium", "fermium", "mendelevium", "nobelium", "lawrencium", "rutherfordium", "dubnium", "seaborgium", "bohrium", "hassium", "meitnerium", "darmstadtium", "roentgenium", "copernicium", "nihonium", "flerovium", "moscovium", "livermorium", "tennessine", "oganesson"
]);

// Направления по кафедрам — для более точного определения темы
const DEPARTMENT_TOPICS = {
    "высшая алгебра": ["теория галуа", "линейная алгебра", "алгебраические структуры", "группы", "кольца", "поля"],
    "исследования операций": ["исследование операций", "оптимизация", "математическое программирование", "теория игр", "принятие решений"],
    "математического анализа": ["математический анализ", "функции", "пределы", "производные", "интегралы", "ряды"],
    "дифференциальных уравнений": ["дифференциальные уравнения", "теория уравнений", "динамические системы"],
    "теории вероятностей": ["теория вероятностей", "статистика", "случайные процессы", "математическая статистика"],
    "дискретной математики": ["дискретная математика", "теория графов", "комбинаторика", "алгоритмы"],
    "компьютерных наук": ["компьютерные науки", "программирование", "алгоритмы", "структуры данных"],
    "информатики": ["информатика", "информационные системы", "базы данных", "программирование"],
    "математической логики": ["математическая логика", "теория множеств", "модельная теория"],
    "теории функций": ["теория функций", "функциональный анализ", "комплексный анализ"],
    "геометрии": ["геометрия", "дифференциальная геометрия", "топология"],
}

// Переводы научных терминов. Сначала используется перевод целой фразы,
// затем — пословный словарь. Исходная формулировка всегда сохраняется в скобках.
const TOPIC_TRANSLATIONS = {
    "probabilistic representation": "вероятностное представление",
    "representation resolvent": "резольвентное представление",
    "resolvent fractional": "дробная резольвента",
    "fractional differential": "дробное дифференциальное исчисление",
    "probabilistic representation resolvent": "вероятностное резольвентное представление",
    "social engineering": "социальная инженерия",
    "social engineering attack": "атака с использованием социальной инженерии",
    "engineering attack": "инженерная атака",
    "social network": "социальная сеть",
    "social networks": "социальные сети",
    "machine learning": "машинное обучение",
    "deep learning": "глубокое обучение",
    "computer vision": "компьютерное зрение",
    "natural language processing": "обработка естественного языка",
    "data analysis": "анализ данных",
    "big data": "большие данные",
    "neural network": "нейронная сеть",
    "neural networks": "нейронные сети",
    "differential equations": "дифференциальные уравнения",
    "partial differential equations": "уравнения в частных производных",
    "numerical methods": "численные методы",
    "finite element": "конечный элемент",
    "finite elements": "конечные элементы",
    "mathematical modeling": "математическое моделирование",
    "mathematical model": "математическая модель",
    "game theory": "теория игр",
    "probability theory": "теория вероятностей",
    "statistical modeling": "статистическое моделирование",
    "fractional calculus": "дробное исчисление",
    "dynamic systems": "динамические системы",
    "dynamical systems": "динамические системы",
    "control systems": "системы управления",
    "optimal control": "оптимальное управление",
    "calibration relations": "калибровочные соотношения",
    "relations nonpolynomial": "неполиномиальные соотношения",
    "nonpolynomial relations": "неполиномиальные соотношения",
    "nonpolynomial splines": "неполиномиальные сплайны",
    "calibration relations nonpolynomial": "калибровочные неполиномиальные соотношения",
    "relations nonpolynomial splines": "неполиномиальные сплайновые соотношения",
    "gamma ray": "гамма-излучение",
    "ray bursts": "всплески излучения",
    "gamma ray bursts": "гамма-всплески",
    "hubble diagram": "диаграмма Хаббла",
    "phase locked": "с фазовой автоподстройкой",
    "thermal cycling": "термическое циклирование",
    "dynamic fracture": "динамическое разрушение",
    "two dimensional": "двумерный",
    "adaptive control": "адаптивное управление",
    "attitude stabilization": "стабилизация ориентации",
    "shock wave": "ударная волна",
    "shock waves": "ударные волны",
    "high entropy": "высокоэнтропийный",
    "monte carlo": "метод Монте-Карло",
    "celestial mechanics": "небесная механика",
    "singular splines": "особые сплайны",
    "polar galaxies": "полярные галактики",
    "electron beam": "электронный пучок",
    "non equilibrium": "неравновесный",
    "two phase": "двухфазный",
    "context free": "контекстно-свободный",
    "context free querying": "контекстно-свободный запрос",
    "boundary value": "краевая задача",
    "simple adaptive control": "простое адаптивное управление",
    "hidden oscillations": "скрытые колебания",
    "hidden attractors": "скрытые аттракторы",
    "transonic flow": "трансзвуковое течение",
    "gas flows": "течения газа",
    "microwave discharge": "сверхвысокочастотный разряд",
    "global stability": "глобальная устойчивость",
    "trigonometric regression": "тригонометрическая регрессия",
    "polynomial regression": "полиномиальная регрессия",
    "planetary satellites": "спутники планет",
    "elastic plastic": "упругопластический",
    "earth rotation": "вращение Земли",
    "asymptotic behavior": "асимптотическое поведение",
    "spiral galaxies": "спиральные галактики",
    "globular clusters": "шаровые скопления",
    "fracture mechanics": "механика разрушения",
    "quantum channels": "квантовые каналы",
    "laser pulses": "лазерные импульсы",
    "laser plasma": "лазерная плазма",
    "femtosecond laser": "фемтосекундный лазер",
    "genome wide association": "полногеномный поиск ассоциаций",
    "cyber physical": "киберфизический",
    "distributed ledger": "распределённый реестр",
    "exoplanetary transit": "транзит экзопланеты",
    "spectral synthesis": "спектральный синтез",
    "polynomial splines": "полиномиальные сплайны",
    "social engineering": "социальная инженерия",
    "phase transition": "фазовый переход",
    "phase transitions": "фазовые переходы",
    "plastic deformation": "пластическая деформация",
    "boundary conditions": "граничные условия",
    "reinforcement learning": "обучение с подкреплением",
    "resource allocation": "распределение ресурсов",
    "gravitational potential": "гравитационный потенциал",
    "lyapunov exponents": "показатели Ляпунова",
    "spherical harmonics": "сферические гармоники",
    "young stars": "молодые звёзды",
    "neutron stars": "нейтронные звёзды",
    "chemical reactions": "химические реакции",
    "free boundary": "свободная граница",
    "accretion disks": "аккреционные диски",
    "massive stars": "массивные звёзды",
    "planetary nebulae": "планетарные туманности",
    "public transport": "общественный транспорт",
    "insurance company": "страховая компания",
    "solar sail": "солнечный парус",
    "additive manufacturing": "аддитивное производство",
    "variational inequalities": "вариационные неравенства",
    "interacting galaxies": "взаимодействующие галактики",
    "quantum wells": "квантовые ямы",
    "three body": "задача трёх тел",
    "rigid body": "твёрдое тело",
    "optimal subspaces": "оптимальные подпространства",
    "boundary control": "граничное управление",
    "orbital dynamics": "орбитальная динамика",
    "dark clouds": "тёмные облака",
    "stellar disks": "звёздные диски",
    "dark halo": "тёмное гало",
    "shock loading": "ударное нагружение",
    "charged particles": "заряженные частицы",
    "stationary noise": "стационарный шум"
};

// Словарь отдельных слов помогает переводить новые комбинации терминов,
// которые ещё не внесены в TOPIC_TRANSLATIONS целиком.
const TOPIC_WORD_TRANSLATIONS = {
    calibration: "калибровочный", relation: "соотношение", relations: "соотношения",
    nonpolynomial: "неполиномиальный", spline: "сплайн", splines: "сплайны",
    gamma: "гамма", ray: "излучение", rays: "лучи", burst: "всплеск", bursts: "всплески",
    diagram: "диаграмма", representation: "представление", probabilistic: "вероятностный",
    resolvent: "резольвента", fractional: "дробный", differential: "дифференциальный",
    social: "социальный", engineering: "инженерный", attack: "атака", network: "сеть",
    networks: "сети", machine: "машинный", learning: "обучение", deep: "глубокий",
    computer: "компьютерный", vision: "зрение", natural: "естественный", language: "язык",
    processing: "обработка", data: "данные", big: "большой", neural: "нейронный",
    equation: "уравнение", equations: "уравнения", partial: "частный", numerical: "численный",
    method: "метод", methods: "методы", finite: "конечный", element: "элемент", elements: "элементы",
    mathematical: "математический", modeling: "моделирование", model: "модель", game: "игра",
    theory: "теория", probability: "вероятность", statistical: "статистический", statistics: "статистика",
    dynamic: "динамический", dynamical: "динамический", dynamics: "динамика", system: "система",
    systems: "системы", control: "управление", optimal: "оптимальный", phase: "фаза", locked: "синхронизированный",
    thermal: "термический", cycling: "циклирование", fracture: "разрушение", two: "двух",
    dimensional: "мерный", adaptive: "адаптивный", attitude: "ориентация", stabilization: "стабилизация",
    shock: "ударный", wave: "волна", waves: "волны", high: "высокий", entropy: "энтропия",
    singular: "особый", monte: "Монте", carlo: "Карло", celestial: "небесный", mechanics: "механика",
    polar: "полярный", galaxies: "галактики", galaxy: "галактика", electron: "электронный",
    beam: "пучок", equilibrium: "равновесие", context: "контекст", free: "свободный",
    querying: "запрос", boundary: "граничный", value: "значение", simple: "простой",
    hidden: "скрытый", oscillations: "колебания", attractors: "аттракторы", transonic: "трансзвуковой",
    flow: "течение", gas: "газ", flows: "течения", microwave: "сверхвысокочастотный",
    discharge: "разряд", global: "глобальный", stability: "устойчивость", trigonometric: "тригонометрический",
    regression: "регрессия", polynomial: "полиномиальный", planetary: "планетарный", satellites: "спутники",
    elastic: "упругий", plastic: "пластический", earth: "Земля", rotation: "вращение",
    asymptotic: "асимптотический", behavior: "поведение", spiral: "спиральный", clusters: "скопления",
    globular: "шаровой", quantum: "квантовый", channels: "каналы", laser: "лазерный",
    pulses: "импульсы", plasma: "плазма", genome: "геномный", association: "ассоциация",
    cyber: "кибернетический", physical: "физический", distributed: "распределённый", ledger: "реестр",
    transit: "транзит", spectral: "спектральный", synthesis: "синтез", transition: "переход",
    transitions: "переходы", deformation: "деформация", conditions: "условия", reinforcement: "с подкреплением",
    resource: "ресурс", allocation: "распределение", gravitational: "гравитационный", potential: "потенциал",
    lyapunov: "Ляпунова", exponents: "показатели", spherical: "сферический", harmonics: "гармоники",
    young: "молодой", stars: "звёзды", neutron: "нейтронный", chemical: "химический", reactions: "реакции",
    accretion: "аккреционный", disks: "диски", massive: "массивный", nebulae: "туманности",
    public: "общественный", transport: "транспорт", insurance: "страховой", company: "компания",
    solar: "солнечный", sail: "парус", additive: "аддитивный", manufacturing: "производство",
    variational: "вариационный", inequalities: "неравенства", interacting: "взаимодействующий",
    wells: "ямы", three: "трёх", body: "тело", rigid: "твёрдый", subspaces: "подпространства",
    orbital: "орбитальный", dark: "тёмный", halo: "гало", loading: "нагружение", charged: "заряженный",
    particles: "частицы", stationary: "стационарный", noise: "шум", hubble: "Хаббла"
};

function displayTopicTerm(term) {
    const original = String(term || "").trim();
    const key = original.toLocaleLowerCase("en").replace(/\s+/g, " ");
    if (!key || !/[a-z]/i.test(key)) return original;

    const exact = TOPIC_TRANSLATIONS[key];
    if (exact) return `${exact} (${original})`;

    const words = key.split(/\s+/);
    const translatedWords = words.map(word => TOPIC_WORD_TRANSLATIONS[word]);
    // Не выдаём частичный или сомнительный перевод за полный.
    if (translatedWords.every(Boolean)) {
        return `${translatedWords.join(" ")} (${original})`;
    }

    // Для неизвестных терминов сохраняем исходное написание, не придумывая перевод.
    return original;
}

// Извлекаем направление научной деятельности с учётом кафедры и ВСЕХ публикаций
function extractMathematicalTopics(publications, department) {
    if (!publications || publications.length === 0) return [];
    const phraseFreq = {};
    const deptKey = (department || "").toLowerCase();

    // Собираем все значимые слова из ВСЕХ названий публикаций
    publications.forEach(pub => {
        const title = (pub.title || "").toLowerCase();
        const words = title.match(/[а-яёa-z]{3,}/g) || [];
        const meaningful = words.filter(w => !STOP_WORDS.has(w));

        // Биграммы (двухсловные фразы) — основной источник тем
        for (let i = 0; i < meaningful.length - 1; i++) {
            const bigram = meaningful[i] + " " + meaningful[i + 1];
            phraseFreq[bigram] = (phraseFreq[bigram] || 0) + 1;
        }

        // Триграммы (трёхсловные фразы)
        for (let i = 0; i < meaningful.length - 2; i++) {
            const trigram = meaningful[i] + " " + meaningful[i + 1] + " " + meaningful[i + 2];
            phraseFreq[trigram] = (phraseFreq[trigram] || 0) + 1;
        }
    });

    // Если есть предопределённые темы для кафедры — проверяем их сначала
    if (deptKey && DEPARTMENT_TOPICS[deptKey]) {
        const deptTopics = DEPARTMENT_TOPICS[deptKey].filter(topic => {
            // Проверяем, есть ли эта тема в публикациях (как биграмма или триграмма)
            return phraseFreq[topic] > 0;
        });
        if (deptTopics.length > 0) {
            return deptTopics.slice(0, 5);
        }
    }

    // Иначе сортируем по частоте и берём топ-5, исключая нетематические фразы
    const nonMathWords = new Set([
        "windows", "azure", "pack", "library", "integration", "enterprise", "aspect", "net",
        "acoustic", "emission", "software", "hardware", "network", "web", "internet", "cloud"
    ]);

    const sorted = Object.entries(phraseFreq)
        .filter(([phrase]) => {
            const words = phrase.split(" ");
            // Исключаем фразы, содержащие нетематические слова
            return !words.some(w => nonMathWords.has(w));
        })
        .sort((a, b) => b[1] - a[1]);

    // Дедупликация: если фраза входит в более длинную выбранную фразу — пропускаем
    const result = [];
    for (const [phrase, freq] of sorted) {
        const isSubsumed = result.some(r => r.includes(phrase) && r !== phrase);
        if (isSubsumed) continue;
        result.push(phrase);
        if (result.length >= 5) break;
    }

    return result;
}

document.addEventListener("DOMContentLoaded", async () => {
    try {
        const response = await fetch("publications.json?v=" + Date.now());
        teachersData = await response.json();
        renderTeachers(teachersData);
        document.getElementById("counter").textContent = teachersData.length;

        // Загружаем уникальные кафедры для фильтра ПОСЛЕ загрузки данных
        const departments = [...new Set(teachersData.map(t => t.department).filter(Boolean))];
        const departmentSelect = document.getElementById("departmentFilter");

        departments.forEach(dept => {
            const option = document.createElement("option");
            option.value = dept;
            option.textContent = dept;
            departmentSelect.appendChild(option);
        });

        // Обработчик поиска
        document.getElementById("searchInput").addEventListener("input", filterTeachers);
        departmentSelect.addEventListener("change", filterTeachers);
    } catch (error) {
        console.error("Ошибка загрузки данных:", error);
        document.getElementById("teachersGrid").innerHTML =
            `<p class="col-span-3 text-red-500 text-center">Ошибка загрузки файла publications.json. Убедитесь, что запуск идет через локальный сервер.</p>`;
    }

    function filterTeachers() {
        const query = document.getElementById("searchInput").value.toLowerCase().trim();
        const selectedDept = document.getElementById("departmentFilter").value;

        const filtered = teachersData.filter(t => {
            const fio = (t.fio || "").toLowerCase();
            const dept = (t.department || "").toLowerCase();
            const disciplines = (t.disciplines || []).join(" ").toLowerCase();
            const topics = extractMathematicalTopics(t.publications, t.department).join(" ").toLowerCase();

            // Фильтр по текстовому запросу
            const matchesSearch = !query ||
                fio.includes(query) ||
                dept.includes(query) ||
                disciplines.includes(query) ||
                topics.includes(query);

            // Фильтр по кафедре - строгое сравнение (оба в нижнем регистре)
            const matchesDept = !selectedDept || dept === selectedDept.toLowerCase();

            return matchesSearch && matchesDept;
        });

        renderTeachers(filtered);
        document.getElementById("counter").textContent = filtered.length;
    }
});

function renderTeachers(list) {
    const grid = document.getElementById("teachersGrid");
    const noResults = document.getElementById("noResults");
    grid.innerHTML = "";

    if (list.length === 0) {
        noResults.classList.remove("hidden");
        return;
    } else {
        noResults.classList.add("hidden");
    }

    list.forEach((t) => {
        const card = document.createElement("div");
        card.className = "bg-white rounded-xl p-6 shadow-sm border border-gray-100 hover:shadow-md transition flex flex-col justify-between";

        const topics = extractMathematicalTopics(t.publications, t.department);
        const topicsHtml = topics.length > 0
            ? topics.map(tag => `<span class="bg-indigo-50 text-indigo-700 text-xs px-2.5 py-1 rounded-full">${displayTopicTerm(tag)}</span>`).join("")
            : '<span class="text-gray-400 text-xs">Темы не определены</span>';

        const disciplinesHtml = (t.disciplines && t.disciplines.length > 0)
            ? `<p class="text-sm text-gray-600 mt-2"><strong>Дисциплины:</strong> ${t.disciplines.slice(0, 3).join(", ")}${t.disciplines.length > 3 ? '...' : ''}</p>`
            : '';

        card.innerHTML = `
            <div>
                <h3 class="font-bold text-lg text-blue-900">${t.fio}</h3>
                <p class="text-xs text-gray-500 mt-0.5">${t.department || 'Кафедра не указана'}</p>
                <div class="flex flex-wrap gap-1.5 mt-3">
                    ${topicsHtml}
                </div>
                ${disciplinesHtml}
            </div>
            <div class="mt-6 pt-4 border-t border-gray-100 flex items-center justify-between">
                <span class="text-xs text-gray-500">Публикаций: ${t.publications ? t.publications.length : 0}</span>
                <button onclick="openTeacherModal('${t.fio.replace(/'/g, "\\'")}')" class="bg-blue-600 text-white text-sm px-4 py-2 rounded-lg hover:bg-blue-700 transition">
                    Подробнее
                </button>
            </div>
        `;
        grid.appendChild(card);
    });
}

function openTeacherModal(fio) {
    const t = teachersData.find(item => item.fio === fio);
    if (!t) return;

    const modalContent = document.getElementById("modalContent");

    const topics = extractMathematicalTopics(t.publications, t.department);
    const topicsHtml = topics.length > 0
        ? topics.map(i => `<span class="bg-indigo-50 text-indigo-700 text-xs px-3 py-1 rounded-full">${displayTopicTerm(i)}</span>`).join("")
        : '<p class="text-gray-400 text-sm">Темы не определены</p>';

    const disciplinesList = (t.disciplines && t.disciplines.length > 0)
        ? t.disciplines.map(d => `<li class="text-sm text-gray-700">${d}</li>`).join("")
        : '<p class="text-gray-400 text-sm">Нет данных</p>';

    const supervisedList = (t.supervised_works && t.supervised_works.length > 0)
        ? t.supervised_works.map(s => `
            <li class="text-sm text-gray-700 mb-3 pb-3 border-b border-gray-100 last:border-0">
                <strong>${s.title || "Без названия"}</strong>
                <span class="text-xs text-gray-500">(${s.year || "год не указан"})</span>
                ${s.student ? `<div class="text-xs text-gray-600 mt-1">Обучающийся: ${s.student}</div>` : ""}
                ${s.program ? `<div class="text-xs text-gray-600">Образовательная программа: ${s.program}</div>` : ""}
                ${s.supervisor ? `<div class="text-xs text-gray-600">Научный руководитель: ${s.supervisor}</div>` : ""}
                ${s.status ? `<div class="text-xs text-blue-600">Статус: ${s.status}</div>` : ""}
            </li>`).join("")
        : '<p class="text-gray-400 text-sm">Подтверждённые сведения о ВКР пока отсутствуют</p>';

    const pubsList = (t.publications && t.publications.length > 0)
        ? t.publications.map(p => `
            <li class="mb-3 pb-3 border-b border-gray-100 last:border-0">
                <a href="${p.url}" target="_blank" class="text-blue-600 hover:underline font-medium text-sm block">${p.title}</a>
                <span class="text-xs text-gray-500">${p.year} — ${p.venue || ''}</span>
            </li>
        `).join("")
        : '<p class="text-gray-400 text-sm">Нет публикаций</p>';

    const pureLink = t.pure_profile_url && t.pure_profile_url !== "not_found"
        ? `<a href="${t.pure_profile_url}" target="_blank" class="text-blue-600 hover:underline text-sm font-medium">Профиль в Pure СПбГУ ↗</a>`
        : '';

    modalContent.innerHTML = `
        <div class="mb-6">
            <h2 class="text-2xl font-bold text-blue-900">${t.fio}</h2>
            <p class="text-sm text-gray-600 mt-1">${t.department || ''}</p>
            <div class="mt-2">${pureLink}</div>
        </div>

        <div class="space-y-6">
            <div>
                <h4 class="font-semibold text-gray-800 mb-2">Направление научной деятельности</h4>
                <div class="flex flex-wrap gap-2">${topicsHtml}</div>
            </div>

            <div>
                <h4 class="font-semibold text-gray-800 mb-2">Преподаваемые дисциплины</h4>
                <ul class="list-disc list-inside space-y-1">${disciplinesList}</ul>
            </div>

            <div>
                <h4 class="font-semibold text-gray-800 mb-2">Руководство студенческими работами</h4>
                <ul class="space-y-2">${supervisedList}</ul>
            </div>

            <div>
                <h4 class="font-semibold text-gray-800 mb-2">Научные публикации (${t.publications ? t.publications.length : 0})</h4>
                <ul class="max-h-60 overflow-y-auto pr-2">${pubsList}</ul>
            </div>
        </div>
    `;

    document.getElementById("teacherModal").classList.remove("hidden");
    document.body.style.overflow = "hidden";
}

function closeModal() {
    document.getElementById("teacherModal").classList.add("hidden");
    document.body.style.overflow = "auto";
}

window.onclick = function(event) {
    const modal = document.getElementById("teacherMenu");
    if (event.target === modal) {
        closeModal();
    }
}