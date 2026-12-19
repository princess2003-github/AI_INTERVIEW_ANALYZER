"""
Curated fallback question bank covering Basic, Intermediate, Advanced,
Conceptual, Coding, and Scenario questions across technical domains & skills.
Used strictly when no live LLM API is configured or available.
"""

from typing import Dict, List

CURATED_QUESTIONS: List[Dict] = [
    # Python / Programming
    {
        "skill": "Python",
        "domain": "Programming",
        "difficulty_level": "basic",
        "question_type": "conceptual",
        "question_text": "Explain the difference between a list and a tuple in Python, including mutability, memory overhead, and when you would choose one over the other.",
        "expected_concepts": ["mutability vs immutability", "hashability for dictionary keys", "memory efficiency", "use cases"],
    },
    {
        "skill": "Python",
        "domain": "Programming",
        "difficulty_level": "intermediate",
        "question_type": "coding",
        "question_text": "Write a Python function (or pseudocode) using a generator or hash map to find the first non-repeating character in a stream or string in O(n) time complexity.",
        "expected_concepts": ["frequency dictionary or Counter", "O(n) linear pass", "preserving insertion order", "edge case empty string"],
    },
    {
        "skill": "Python",
        "domain": "Programming",
        "difficulty_level": "advanced",
        "question_type": "scenario",
        "question_text": "Your FastAPI Python service handles both CPU-heavy ML inference and high-concurrency I/O requests. Explain how the Python GIL affects concurrency and how you would architect workers using asyncio, multiprocessing, or thread pools.",
        "expected_concepts": ["Global Interpreter Lock (GIL)", "asyncio event loop for I/O-bound tasks", "multiprocessing for CPU-bound inference", "worker pool / queue isolation"],
    },
    # SQL / Data Science
    {
        "skill": "SQL",
        "domain": "Data Science",
        "difficulty_level": "basic",
        "question_type": "conceptual",
        "question_text": "Compare INNER JOIN, LEFT JOIN, and the difference between WHERE and HAVING clauses in SQL.",
        "expected_concepts": ["row filtering before vs after aggregation", "null handling in outer joins", "group by aggregation"],
    },
    {
        "skill": "SQL",
        "domain": "Data Science",
        "difficulty_level": "intermediate",
        "question_type": "coding",
        "question_text": "Write a SQL query using window functions (such as DENSE_RANK or ROW_NUMBER) to retrieve the top 3 highest-paid employees within each department.",
        "expected_concepts": ["PARTITION BY department", "ORDER BY salary DESC", "DENSE_RANK or ROW_NUMBER", "CTE or subquery filtering"],
    },
    {
        "skill": "SQL",
        "domain": "Data Science",
        "difficulty_level": "advanced",
        "question_type": "scenario",
        "question_text": "An analytical query joining 50 million job postings takes 45 seconds in PostgreSQL. Walk through how you would diagnose and optimize it using EXPLAIN ANALYZE, indexing strategies, and partitioning.",
        "expected_concepts": ["EXPLAIN ANALYZE execution plan", "composite or B-tree/GIN indexes", "avoiding sequential scans", "table partitioning or materialized views"],
    },
    # AI/ML: PyTorch, BERT, LLMs, RAG, LSTM
    {
        "skill": "PyTorch",
        "domain": "AI/ML",
        "difficulty_level": "basic",
        "question_type": "conceptual",
        "question_text": "What is autograd in PyTorch, and why must we call optimizer.zero_grad() before loss.backward() during training?",
        "expected_concepts": ["computational graph", "gradient accumulation by default", "backward pass backpropagation", "parameter update step"],
    },
    {
        "skill": "BERT",
        "domain": "AI/ML",
        "difficulty_level": "intermediate",
        "question_type": "conceptual",
        "question_text": "How does BERT's bidirectional self-attention mechanism differ from unidirectional autoregressive models, and why is masked language modeling effective for skill extraction?",
        "expected_concepts": ["bidirectional context encoding", "self-attention weights", "masked language modeling (MLM)", "contextual token embeddings"],
    },
    {
        "skill": "Large Language Models",
        "domain": "AI/ML",
        "difficulty_level": "advanced",
        "question_type": "scenario",
        "question_text": "You are deploying an enterprise RAG system over technical manuals, and users report hallucinated API parameters. How would you redesign chunking, retrieval, reranking, and grounding evaluation?",
        "expected_concepts": ["semantic chunking & overlap", "hybrid dense+BM25 retrieval", "cross-encoder reranking", "faithfulness / citation grounding checks"],
    },
    {
        "skill": "LSTM",
        "domain": "AI/ML",
        "difficulty_level": "intermediate",
        "question_type": "conceptual",
        "question_text": "Explain how the forget, input, and output gates inside an LSTM cell solve the vanishing gradient problem compared to a vanilla RNN.",
        "expected_concepts": ["cell state highway", "forget gate sigmoid control", "input/output gates", "vanishing gradient mitigation"],
    },
    {
        "skill": "RAG",
        "domain": "AI/ML",
        "difficulty_level": "intermediate",
        "question_type": "coding",
        "question_text": "Describe the pipeline and key code logic to embed document chunks, store them in a vector index, and retrieve top-k cosine-similar passages for an LLM prompt.",
        "expected_concepts": ["embedding normalization", "cosine similarity search", "top-k context injection", "prompt grounding"],
    },
    # Cloud & DevOps: Docker, Kubernetes, AWS
    {
        "skill": "Docker",
        "domain": "Cloud",
        "difficulty_level": "basic",
        "question_type": "conceptual",
        "question_text": "What is the difference between a Docker image and a Docker container, and how do multi-stage builds reduce production image sizes?",
        "expected_concepts": ["read-only layered image vs writable container", "multi-stage build discarding build tools", "smaller attack surface and faster pulls"],
    },
    {
        "skill": "Kubernetes",
        "domain": "Cloud",
        "difficulty_level": "intermediate",
        "question_type": "scenario",
        "question_text": "A Kubernetes Pod serving an ML API keeps entering CrashLoopBackOff under load. Explain how you inspect logs/events and configure liveness/readiness probes and resource limits.",
        "expected_concepts": ["kubectl describe/logs", "OOMKilled or exit codes", "readiness vs liveness probes", "CPU/memory requests and limits"],
    },
    {
        "skill": "AWS",
        "domain": "Cloud",
        "difficulty_level": "advanced",
        "question_type": "scenario",
        "question_text": "Design a fault-tolerant, least-privilege AWS architecture for a multi-tenant AI SaaS backend handling file uploads and asynchronous model inference.",
        "expected_concepts": ["VPC private subnets & IAM least privilege", "S3 + SQS async queue", "Auto Scaling / ECS or EKS", "CloudWatch observability"],
    },
    # Web Development: FastAPI, React, REST APIs
    {
        "skill": "FastAPI",
        "domain": "Web Development",
        "difficulty_level": "basic",
        "question_type": "conceptual",
        "question_text": "How does FastAPI leverage Python type hints and Pydantic models for request validation and automatic OpenAPI documentation?",
        "expected_concepts": ["Pydantic schema validation", "automatic 422 error responses", "OpenAPI / Swagger generation", "dependency injection"],
    },
    {
        "skill": "React",
        "domain": "Web Development",
        "difficulty_level": "intermediate",
        "question_type": "coding",
        "question_text": "How would you implement a debounced search hook in React using useState and useEffect while preventing stale race-condition responses from an API?",
        "expected_concepts": ["useEffect cleanup timer (clearTimeout)", "AbortController or active flag", "dependency array management"],
    },
    {
        "skill": "REST APIs",
        "domain": "Web Development",
        "difficulty_level": "advanced",
        "question_type": "scenario",
        "question_text": "Explain idempotency in REST API design, JWT authentication trade-offs versus session cookies, and how you enforce rate limiting across distributed API replicas.",
        "expected_concepts": ["idempotency keys for POST/PUT", "stateless JWT vs revocation", "Redis token-bucket / sliding-window rate limiter"],
    },
    # Cybersecurity
    {
        "skill": "Cryptography",
        "domain": "Cybersecurity",
        "difficulty_level": "basic",
        "question_type": "conceptual",
        "question_text": "Why must user passwords be stored using slow salted hashing (like Argon2 or bcrypt) instead of fast hashes like SHA-256 or symmetric encryption?",
        "expected_concepts": ["rainbow table resistance via unique salt", "work factor / memory-hardness against brute force", "one-way hashing vs reversible encryption"],
    },
    {
        "skill": "Penetration Testing",
        "domain": "Cybersecurity",
        "difficulty_level": "intermediate",
        "question_type": "scenario",
        "question_text": "During an OWASP audit of a web app, you discover SQL injection and broken object-level authorization (BOLA). Explain how each vulnerability occurs and how to remediate them.",
        "expected_concepts": ["parameterized queries / ORM binding", "server-side ownership authorization checks", "input validation"],
    },
    {
        "skill": "Network Security",
        "domain": "Cybersecurity",
        "difficulty_level": "advanced",
        "question_type": "scenario",
        "question_text": "Describe Zero Trust Network Architecture principles and how you would segment microservices using mTLS, short-lived certificates, and SIEM anomaly monitoring.",
        "expected_concepts": ["never trust always verify", "mutual TLS (mTLS) service identity", "micro-segmentation", "continuous telemetry in SIEM"],
    },
]

