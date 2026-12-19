"""
Configurable technical skill taxonomy for HireSense AI.
Extend SKILL_TAXONOMY to add new skills, aliases, or inferred relationships.
"""

from typing import TypedDict


class SkillDefinition(TypedDict):
    name: str
    category: str
    aliases: list[str]
    implies: list[str]  # soft inferred skills when this skill is explicitly present


SKILL_TAXONOMY: list[SkillDefinition] = [
    # Programming
    {"name": "Python", "category": "Programming", "aliases": ["python3", "py", "python 3"], "implies": []},
    {"name": "Java", "category": "Programming", "aliases": ["java8", "java11", "java17", "core java"], "implies": []},
    {"name": "C++", "category": "Programming", "aliases": ["cpp", "c plus plus"], "implies": []},
    {"name": "C#", "category": "Programming", "aliases": ["csharp", "c sharp", ".net"], "implies": []},
    {"name": "C", "category": "Programming", "aliases": ["c language", "ansi c"], "implies": []},
    {"name": "JavaScript", "category": "Programming", "aliases": ["js", "es6", "ecmascript", "javascript/es6"], "implies": []},
    {"name": "TypeScript", "category": "Programming", "aliases": ["ts"], "implies": ["JavaScript"]},
    {"name": "Go", "category": "Programming", "aliases": ["golang"], "implies": []},
    {"name": "Rust", "category": "Programming", "aliases": ["rustlang"], "implies": []},
    {"name": "R", "category": "Programming", "aliases": ["r language", "rstudio"], "implies": []},
    {"name": "Bash", "category": "Programming", "aliases": ["shell scripting", "shell", "zsh"], "implies": ["Linux"]},

    # Frontend
    {"name": "React", "category": "Frontend", "aliases": ["reactjs", "react.js", "react 18"], "implies": ["JavaScript"]},
    {"name": "Next.js", "category": "Frontend", "aliases": ["nextjs"], "implies": ["React", "JavaScript"]},
    {"name": "Vue.js", "category": "Frontend", "aliases": ["vuejs", "vue"], "implies": ["JavaScript"]},
    {"name": "Angular", "category": "Frontend", "aliases": ["angularjs"], "implies": ["TypeScript"]},
    {"name": "HTML", "category": "Frontend", "aliases": ["html5"], "implies": []},
    {"name": "CSS", "category": "Frontend", "aliases": ["css3", "scss", "sass"], "implies": []},
    {"name": "Tailwind CSS", "category": "Frontend", "aliases": ["tailwind", "tailwindcss"], "implies": ["CSS"]},
    {"name": "Vite", "category": "Frontend", "aliases": ["vitejs"], "implies": []},
    {"name": "Redux", "category": "Frontend", "aliases": ["redux toolkit", "rtk"], "implies": ["React"]},

    # Backend
    {"name": "FastAPI", "category": "Backend", "aliases": ["fast api"], "implies": ["Python", "REST APIs"]},
    {"name": "Flask", "category": "Backend", "aliases": [], "implies": ["Python", "REST APIs"]},
    {"name": "Django", "category": "Backend", "aliases": ["django rest framework", "drf"], "implies": ["Python", "REST APIs"]},
    {"name": "Node.js", "category": "Backend", "aliases": ["nodejs", "node"], "implies": ["JavaScript"]},
    {"name": "Express", "category": "Backend", "aliases": ["express.js", "expressjs"], "implies": ["Node.js", "REST APIs"]},
    {"name": "Spring Boot", "category": "Backend", "aliases": ["springboot"], "implies": ["Java", "REST APIs"]},
    {"name": "REST APIs", "category": "Backend", "aliases": ["rest api", "restful", "restful api", "rest"], "implies": []},
    {"name": "GraphQL", "category": "Backend", "aliases": ["gql"], "implies": []},
    {"name": "Microservices", "category": "Backend", "aliases": ["microservice architecture"], "implies": []},
    {"name": "SQLAlchemy", "category": "Backend", "aliases": ["sqlalchemy orm"], "implies": ["Python", "SQL"]},
    {"name": "Celery", "category": "Backend", "aliases": [], "implies": ["Python"]},
    {"name": "gRPC", "category": "Backend", "aliases": ["protobuf"], "implies": []},

    # Databases
    {"name": "SQL", "category": "Databases", "aliases": ["structured query language", "t-sql", "pl/sql"], "implies": []},
    {"name": "PostgreSQL", "category": "Databases", "aliases": ["postgres", "psql", "pgvector"], "implies": ["SQL"]},
    {"name": "MySQL", "category": "Databases", "aliases": ["mariadb"], "implies": ["SQL"]},
    {"name": "MongoDB", "category": "Databases", "aliases": ["mongo", "mongoose"], "implies": []},
    {"name": "SQLite", "category": "Databases", "aliases": ["sqlite3"], "implies": ["SQL"]},
    {"name": "Redis", "category": "Databases", "aliases": ["redis cache"], "implies": []},
    {"name": "Elasticsearch", "category": "Databases", "aliases": ["elastic search", "opensearch"], "implies": []},
    {"name": "Vector Databases", "category": "Databases", "aliases": ["vector db", "chromadb", "chroma", "pinecone", "qdrant", "weaviate", "faiss", "milvus"], "implies": ["Embeddings"]},

    # Machine Learning & Data Science
    {"name": "Scikit-learn", "category": "Machine Learning", "aliases": ["sklearn", "scikit learn"], "implies": ["Python", "Machine Learning"]},
    {"name": "XGBoost", "category": "Machine Learning", "aliases": ["xgb"], "implies": ["Machine Learning"]},
    {"name": "LightGBM", "category": "Machine Learning", "aliases": ["lgbm"], "implies": ["Machine Learning"]},
    {"name": "CatBoost", "category": "Machine Learning", "aliases": [], "implies": ["Machine Learning"]},
    {"name": "Pandas", "category": "Machine Learning", "aliases": [], "implies": ["Python"]},
    {"name": "NumPy", "category": "Machine Learning", "aliases": ["numpy"], "implies": ["Python"]},
    {"name": "SciPy", "category": "Machine Learning", "aliases": [], "implies": ["Python"]},
    {"name": "Machine Learning", "category": "Machine Learning", "aliases": ["ml", "supervised learning", "unsupervised learning", "predictive modeling"], "implies": []},
    {"name": "Feature Engineering", "category": "Machine Learning", "aliases": [], "implies": ["Machine Learning"]},
    {"name": "MLflow", "category": "Machine Learning", "aliases": ["ml flow"], "implies": ["MLOps"]},
    {"name": "MLOps", "category": "Machine Learning", "aliases": ["ml ops", "model deployment"], "implies": []},
    {"name": "Statistics", "category": "Machine Learning", "aliases": ["statistical modeling", "hypothesis testing", "a/b testing", "probability"], "implies": []},
    {"name": "Data Visualization", "category": "Machine Learning", "aliases": ["matplotlib", "seaborn", "plotly", "tableau", "power bi"], "implies": []},
    {"name": "Apache Spark", "category": "Machine Learning", "aliases": ["pyspark", "spark"], "implies": []},
    {"name": "Apache Airflow", "category": "Machine Learning", "aliases": ["airflow"], "implies": []},

    # Deep Learning & NLP
    {"name": "PyTorch", "category": "Deep Learning", "aliases": ["pytorch", "torch"], "implies": ["Python", "Deep Learning"]},
    {"name": "TensorFlow", "category": "Deep Learning", "aliases": ["tf", "tensorflow 2"], "implies": ["Deep Learning"]},
    {"name": "Keras", "category": "Deep Learning", "aliases": [], "implies": ["Deep Learning"]},
    {"name": "Deep Learning", "category": "Deep Learning", "aliases": ["neural networks", "cnn", "rnn", "lstm"], "implies": ["Machine Learning"]},
    {"name": "NLP", "category": "Deep Learning", "aliases": ["natural language processing", "text mining", "named entity recognition", "ner", "spacy", "nltk"], "implies": ["Machine Learning"]},
    {"name": "Computer Vision", "category": "Deep Learning", "aliases": ["opencv", "yolo", "image classification", "object detection"], "implies": ["Deep Learning"]},
    {"name": "ONNX", "category": "Deep Learning", "aliases": ["onnx runtime"], "implies": []},

    # Generative AI
    {"name": "LLMs", "category": "Generative AI", "aliases": ["llm", "large language models", "large language model", "gpt", "claude", "gemini", "openai api", "prompt engineering"], "implies": ["NLP"]},
    {"name": "RAG", "category": "Generative AI", "aliases": ["retrieval augmented generation", "retrieval-augmented generation"], "implies": ["LLMs", "Embeddings"]},
    {"name": "LangChain", "category": "Generative AI", "aliases": ["lang chain"], "implies": ["LLMs"]},
    {"name": "LangGraph", "category": "Generative AI", "aliases": ["lang graph"], "implies": ["LLMs"]},
    {"name": "Hugging Face", "category": "Generative AI", "aliases": ["huggingface", "hf transformers"], "implies": ["Transformers"]},
    {"name": "Transformers", "category": "Generative AI", "aliases": ["transformer models", "bert", "roberta", "t5", "sentence-transformers"], "implies": ["Deep Learning", "NLP"]},
    {"name": "Embeddings", "category": "Generative AI", "aliases": ["semantic search", "vector embeddings", "text embeddings"], "implies": ["NLP"]},
    {"name": "Fine-tuning", "category": "Generative AI", "aliases": ["lora", "qlora", "peft", "rlhf"], "implies": ["LLMs"]},
    {"name": "LlamaIndex", "category": "Generative AI", "aliases": ["llama index", "gpt index"], "implies": ["RAG", "LLMs"]},

    # Cloud & DevOps
    {"name": "AWS", "category": "Cloud & DevOps", "aliases": ["amazon web services", "ec2", "s3", "lambda", "sagemaker", "eks", "ecs"], "implies": []},
    {"name": "Azure", "category": "Cloud & DevOps", "aliases": ["microsoft azure", "azure ml", "aks"], "implies": []},
    {"name": "GCP", "category": "Cloud & DevOps", "aliases": ["google cloud", "google cloud platform", "bigquery", "vertex ai"], "implies": []},
    {"name": "Docker", "category": "Cloud & DevOps", "aliases": ["dockerfile", "docker compose", "containerization", "containers"], "implies": []},
    {"name": "Kubernetes", "category": "Cloud & DevOps", "aliases": ["k8s", "helm"], "implies": ["Docker"]},
    {"name": "Git", "category": "Cloud & DevOps", "aliases": ["github", "gitlab", "bitbucket", "version control"], "implies": []},
    {"name": "Linux", "category": "Cloud & DevOps", "aliases": ["ubuntu", "unix", "debian", "centos"], "implies": []},
    {"name": "CI/CD", "category": "Cloud & DevOps", "aliases": ["github actions", "jenkins", "gitlab ci", "circleci"], "implies": ["Git"]},
    {"name": "Terraform", "category": "Cloud & DevOps", "aliases": ["iac", "infrastructure as code"], "implies": []},
    {"name": "Nginx", "category": "Cloud & DevOps", "aliases": ["reverse proxy"], "implies": []},

    # Testing & Engineering Practices
    {"name": "Pytest", "category": "Testing & QA", "aliases": ["unit testing", "unittest"], "implies": ["Python"]},
    {"name": "Jest", "category": "Testing & QA", "aliases": ["vitest", "react testing library"], "implies": ["JavaScript"]},
    {"name": "Agile", "category": "Engineering", "aliases": ["scrum", "kanban", "jira"], "implies": []},
    {"name": "System Design", "category": "Engineering", "aliases": ["distributed systems", "scalability"], "implies": []},
]


def get_skill_lookup() -> dict[str, SkillDefinition]:
    return {item["name"].lower(): item for item in SKILL_TAXONOMY}


def get_canonical_skill_names() -> list[str]:
    return [item["name"] for item in SKILL_TAXONOMY]
