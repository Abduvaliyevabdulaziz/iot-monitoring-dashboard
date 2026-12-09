pipeline {
    agent any
    options {
        disableConcurrentBuilds()
        skipDefaultCheckout()
    }
    triggers {
        pollSCM('H/2 * * * *')
    }
    environment {
        IMAGE_NAME = 'iot-monitoring-dashboard'
        CONTAINER_NAME = 'iot-dashboard'
        MQTT_BROKER = '192.168.232.253'
    }
    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }
        stage('Syntax') {
            steps {
                sh '''
                    python3 -m py_compile app.py agent.py test_app.py
                '''
            }
        }
        stage('Test') {
            steps {
                sh '''
                    python3 -m pip install --user -r requirements.txt pytest &&
                    python3 -m pytest -v
                '''
            }
        }
        stage('Build') {
            steps {
                sh 'docker build -t ${IMAGE_NAME}:${BUILD_NUMBER} .'
            }
        }
        stage('Deploy') {
            steps {
                sh '''
                    docker rm -f ${CONTAINER_NAME} || true
                    docker run -d --name ${CONTAINER_NAME} \
                      -e MQTT_BROKER=${MQTT_BROKER} \
                      -p 127.0.0.1:5000:5000 \
                      ${IMAGE_NAME}:${BUILD_NUMBER}
                '''
            }
        }
        stage('Verify') {
            steps {
                sh '''
                    sleep 3
                    curl --fail --retry 10 --retry-delay 2 --retry-all-errors \
                      http://127.0.0.1:5000/health
                '''
            }
        }
    }
    post {
        failure {
            sh 'docker logs --tail 50 ${CONTAINER_NAME} || true'
        }
    }
}
