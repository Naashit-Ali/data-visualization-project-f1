# Container for Hugging Face Spaces (Docker SDK) or any Docker host.
FROM python:3.11-slim

RUN useradd -m -u 1000 user
USER user
ENV PATH="/home/user/.local/bin:$PATH"
WORKDIR /home/user/app

COPY --chown=user requirements-deploy.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements-deploy.txt

COPY --chown=user dashboard.py .
COPY --chown=user src ./src
COPY --chown=user data/processed ./data/processed

EXPOSE 7860
CMD ["panel", "serve", "dashboard.py", "--address", "0.0.0.0", "--port", "7860", \
     "--allow-websocket-origin", "*", "--num-procs", "1"]
