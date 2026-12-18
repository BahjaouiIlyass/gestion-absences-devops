\# Gestion des absences : pipeline CI/CD DevOps



Application web Flask + MariaDB avec chaîne CI/CD complète.



\## Pipeline

Git/GitHub → tests (pytest) → qualité (flake8) → build Docker → Docker Hub → supervision (Prometheus/Grafana) → logs (Loki/Alloy)



\## Lancer le projet

&#x20;   docker compose up -d --build



\- Site : http://localhost:5000 (admin / admin123)

\- Prometheus : http://localhost:9090

\- Grafana : http://localhost:3000



\## CI/CD

\- GitHub Actions : .github/workflows/ci.yml

\- Jenkins : Jenkinsfile (déclenchement automatique par polling SCM)



demo 
demo 
demo 
demo 
demo 
