pipeline {
    agent any

    triggers {
        pollSCM('H/2 * * * *')
    }

    environment {
        DB_HOST = 'ci-db'
        DB_USER = 'root'
        DB_PASSWORD = 'rootpass'
        DB_NAME = 'gestion_absences'
    }

    stages {
        stage('Récupérer le code') {
            steps {
                checkout scm
            }
        }

        stage('Installer les dépendances') {
            steps {
                sh 'python3 -m venv venv'
                sh './venv/bin/pip install -r requirements-dev.txt'
            }
        }

        stage('Qualité (flake8)') {
            steps {
                sh './venv/bin/python -m flake8 .'
            }
        }

        stage('Base de données de test') {
            steps {
                sh 'docker rm -f ci-db || true'
                sh 'docker run -d --name ci-db --network cinet -e MARIADB_ROOT_PASSWORD=rootpass -e MARIADB_DATABASE=gestion_absences mariadb:10.11'
                sh 'for i in $(seq 1 30); do docker exec ci-db healthcheck.sh --connect --innodb_initialized && break; sleep 2; done'
            }
        }

        stage('Tests (pytest)') {
            steps {
                sh './venv/bin/python -m pytest -v'
            }
        }

        stage('Construire l\'image Docker') {
            steps {
                sh 'docker build -t gestion-absences:${BUILD_NUMBER} .'
            }
        }
    }

    post {
        always {
            sh 'docker rm -f ci-db || true'
        }
    }
}