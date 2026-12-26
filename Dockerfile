# ShowMe's server: the maths checker, the tutorials and, with a language model connected, any request.
#   docker build -t showme . && docker run -p 8000:8000 showme        then http://localhost:8000/chat
# The live cooking coach isn't in it: that needs PyTorch and the large detector (docs/GUIDE.md).
FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

# what it needs changes less often than the code, so it is a layer of its own
COPY pyproject.toml ./
RUN python -c "import tomllib; print('\n'.join(tomllib.load(open('pyproject.toml', 'rb'))['project']['dependencies']))" > needs.txt && pip install -r needs.txt && rm needs.txt

COPY server server
COPY web web
COPY recipes recipes
COPY tutorials tutorials
COPY evals evals
COPY models/ocr.onnx models/ocr.onnx

RUN useradd --create-home showme
USER showme
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/api/health', timeout=4)"]
CMD ["uvicorn", "showme.app:app", "--app-dir", "server", "--host", "0.0.0.0", "--port", "8000"]
