// R0: the one Job DSL script that creates the three pipeline jobs.
// Run by a freestyle "seed" job (Git checkout of this repo + "Process Job DSLs").

def repo = 'https://github.com/mosheilan942/Elbit-home-assignment.git'

def pipelines = [
    [name: 'job1-build-python-app',  file: 'pipelines/Jenkinsfile.app',   after: null,
     text: 'R1: build the Flask app image and push it to Docker Hub (elbitpythonapp).'],
    [name: 'job2-build-nginx-proxy', file: 'pipelines/Jenkinsfile.nginx', after: 'job1-build-python-app',
     text: 'R2: build the Nginx reverse proxy image and push it to Docker Hub (elbitnginxproxyapp).'],
    [name: 'job3-e2e-test',          file: 'pipelines/Jenkinsfile.e2e',   after: 'job2-build-nginx-proxy',
     text: 'R3: run both images, expose Nginx on 127.0.0.1 only, send a request and verify it.'],
]

pipelines.each { p ->
    pipelineJob(p.name) {
        description(p.text)
        if (p.after) {
            // D3: start this job when the previous one succeeds.
            properties {
                pipelineTriggers {
                    triggers {
                        upstream {
                            upstreamProjects(p.after)
                        }
                    }
                }
            }
        }
        definition {
            cpsScm {
                scm {
                    git {
                        remote { url(repo) }
                        branch('*/main')
                    }
                }
                scriptPath(p.file)
                lightweight(true)
            }
        }
    }
}
