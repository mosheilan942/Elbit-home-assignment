// Job 1 (R1): build the Flask app image and push it to Docker Hub.
pipeline {
    agent any
    environment {
        // The Homebrew launch agent starts Jenkins with PATH=/usr/bin:/bin:/usr/sbin:/sbin.
        // /usr/local/bin stays out on purpose: docker-credential-osxkeychain there would
        // move the Docker Hub token into the macOS keychain.
        PATH = "/opt/homebrew/bin:${env.PATH}"
        IMAGE = 'elbitpythonapp'
        CONTEXT = 'app'
    }
    stages {
        stage('Build') {
            steps {
                script {
                    env.TAG = "${env.BUILD_NUMBER}-" + sh(script: 'git rev-parse --short=7 HEAD', returnStdout: true).trim()
                }
                sh 'docker build -t "$IMAGE:$TAG" "$CONTEXT"'
            }
        }
        stage('Push') {
            environment {
                // A login folder for this build only, deleted in post.
                DOCKER_CONFIG = "${env.WORKSPACE}@tmp/docker-config"
            }
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub', usernameVariable: 'DH_USER', passwordVariable: 'DH_TOKEN')]) {
                    sh '''
                        mkdir -p "$DOCKER_CONFIG"
                        printf '%s' "$DH_TOKEN" | docker login --username "$DH_USER" --password-stdin
                        for t in "$TAG" latest; do
                            docker tag "$IMAGE:$TAG" "$DH_USER/$IMAGE:$t"
                            docker push "$DH_USER/$IMAGE:$t"
                        done
                    '''
                }
            }
            post {
                always {
                    sh 'docker logout >/dev/null 2>&1 || true; rm -rf "$DOCKER_CONFIG"'
                }
            }
        }
    }
}
