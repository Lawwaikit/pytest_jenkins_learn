// =============================
// 1. 公共函数
// =============================
def cleanWorkspace() {
    echo '清理旧工作空间'
    // jenkins agent
    cleanWs()

    // // docker agent
    // sh 'rm -rf ${WORKSPACE}/* ${WORKSPACE}/.[!.]* ${WORKSPACE}/..?* || true'
}

def printBuildInfo(){
    echo "项目名称：${env.PROJECT_NAME}"
    echo "Job 名称: ${env.JOB_NAME}"
    echo "构建 ID: ${env.BUILD_ID}"
    echo "构建编号：${env.BUILD_NUMBER}"
    echo "工作目录：${env.WORKSPACE}"
    echo "Jenkins 服务地址：${env.JENKINS_URL}"
    echo "构建编号：${currentBuild.number}"
    echo "构建结果：${currentBuild.currentResult}"
    echo "构建持续时间：${currentBuild.duration} ms"
    echo "构建完整显示名称：${currentBuild.fullDisplayName}"

    gitInfo()
}



def installDependencies() {
    // jenkins agent
    echo '创建 Python 虚拟环境并安装依赖'
    sh '''
        python -m venv venv
        venv/bin/python -m pip install \
            --cache-dir "$JENKINS_HOME/build-cache/pytest-automation/pip" \
            -r requirements.txt
    '''

    // // docker agent
    // echo '安装依赖'
    // sh '''
    //     python -m pip install -r requirements.txt
    // '''
}

def prepareAllureHistory() {
    sh 'mkdir -p reports/junit reports/allure-results'

    if (fileExists('reports/allure-report/history')) {
        echo '发现历史报告数据，开始复制'

        sh '''
            mkdir -p reports/allure-results/history

            cp -a reports/allure-report/history/. \
                reports/allure-results/history/
        '''
    } else {
        echo '未发现历史报告数据，跳过复制'
    }
}


def checkoutCode() {
    gitInfo()
    checkout([
        $class: 'GitSCM',
        branches: [[name: "*/${params.BRANCH_NAME}"]],
        userRemoteConfigs: [[
            url: env.GIT_URL
        ]]
    ])

    echo "实际拉取分支：${env.GIT_BRANCH}"
}

def gitInfo(){
    echo "Git 信息："
    echo "GIT_URL: ${env.GIT_URL}"
    echo "BRANCH_NAME: ${env.BRANCH_NAME}"
    echo "GIT_BRANCH: ${env.GIT_BRANCH}"
    echo "GIT_COMMIT: ${env.GIT_COMMIT}"
    echo "PR ID: ${env.CHANGE_ID}"
    echo "PR Target: ${env.CHANGE_TARGET}"
    echo "PR Source: ${env.CHANGE_BRANCH}"
    
}

def buildTestCommand(mark) {
    def command = 'pytest -v --tb=no '

    if (mark != "") {
        command += " -m ${mark} "
    }

    command += ' --junitxml=reports/junit/junit.xml '
    command += ' --alluredir=reports/allure-results '

    return command
}

def runTests(mark) {
    def testCommand = buildTestCommand(mark)

    echo "执行测试命令：${testCommand}"

    sh testCommand
}

def publishJUnitReport() {
    echo '发布 JUnit 测试报告'

    junit(
        testResults: 'reports/junit/junit.xml',
        allowEmptyResults: true
    )
}

def publishAllureReport() {
    echo '发布 Allure 测试报告'

    allure([
        results: [[path: 'reports/allure-results']]
    ])
}

def archiveTestArtifacts() {
    echo '归档测试结果'

    archiveArtifacts(
        artifacts: 'reports/allure-results/**,reports/junit/**',
        allowEmptyArchive: true
    )
}





// =============================
// 2. Pipeline 主体
// =============================



pipeline {
    options {
        buildDiscarder(
            logRotator(
                numToKeepStr: '20',
                daysToKeepStr: '30',
                artifactNumToKeepStr: '10',
                artifactDaysToKeepStr: '15'
            )   
        )

        timestamps()
        disableConcurrentBuilds()
    }
    agent any
    // agent {
    //     docker {
    //         image 'python:3.12-slim'
    //         args '-u root:root --add-host=host.docker.internal:host-gateway'
    //     }
    // }
    environment {
        PROJECT_NAME = 'pytest_jenkins_learn'
        PYTHONUNBUFFERED = '1'
        PATH = "${WORKSPACE}/venv/bin:${env.PATH}"
        GIT_URL = 'https://github.com/Lawwaikit/pytest_jenkins_learn.git'
    }

    parameters {
        choice(
            name: 'TEST_SCOPE',
            choices: ['all', 'smoke'],
            description: '选择测试范围'
        )
    }

    stages {
        // stage('Check Jenkins Environment') {
        //     steps {
        //         sh 'id && whoami'
        //         sh 'docker version'
        //         sh 'docker ps'
        //     }
        // }
        // stage('Check Container Environment') {
        //     steps {
        //         sh 'python --version'
        //         sh 'pip --version'
        //     }
        // }
        // stage('Clean Workspace') {
        //     steps {
        //         cleanWorkspace()
        //     }
        // }
        stage('Prepare Allure History') {
            steps {
                prepareAllureHistory()
            }
        }

        stage('查看构建信息'){
            steps{  
                printBuildInfo()
            }  
        }
        // stage('Checkout') {
        //     steps {
        //         checkoutCode()
        //     }
        // }
        stage('Install Dependencies') {
            steps {
                installDependencies()
            }
        }

        stage('Main Full Test') {
            when {
                branch 'multi/main'
            }
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    script {
                        runTests('')
                    }
                }
            }
        }

        stage('Develop Regression Test') {
            when {
                branch 'multi/develop'
            }
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    script {
                        runTests('regression')
                    }
                }
            }
        }

        stage('Feature Smoke Test') {
            when {
                expression {
                    return env.BRANCH_NAME?.startsWith('multi/feature/')
                }
            }
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    script {
                        runTests('smoke')
                    }
                }
            }
        }

        stage('PR Validation') {
            when {
                changeRequest()
            }
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    script {
                        runTests('smoke')
                    }
                }
            }
        }

        // stage('Run Tests') {
        //     steps {
        //         catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
        //             script {
        //                 runTests()
        //             }
        //         }
        //     }
        // }
    }
    post {
        success {
            echo 'Build completed successfully.'
        }
        failure {
            echo 'Build failed. Check the stage logs.'
        }
        always {
            script {
                echo "初始构建状态：${currentBuild.currentResult}"

                publishJUnitReport()
                echo "JUnit 发布后：${currentBuild.currentResult}"

                publishAllureReport()
                echo "Allure 发布后：${currentBuild.currentResult}"

                archiveTestArtifacts()
                echo "归档后：${currentBuild.currentResult}"
            }
        }
    }
}
    