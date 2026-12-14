# 로그 1: PowerShell에서 git 명령을 인식하지 못함

## 증상
- `git --version` 실행 시 `CommandNotFoundException` 발생

## 처음 의심한 것
- Git 설치가 실패했을 것

## 확인한 것
- 같은 시점에 Git Bash 창은 정상적으로 열렸음 (설치 자체는 성공)
- 오류가 난 PowerShell 창은 Git 설치 전부터 열려 있던 창이었음

## 원인
- 이미 열려 있던 터미널 세션은 설치 후 갱신된 PATH(환경 변수)를 읽지 못함

## 해결
- PowerShell을 완전히 닫았다가 새로 열자 `git version 2.56.1.windows.2` 정상 출력

## 배운 점
- 프로그램을 설치한 뒤에는 터미널을 새로 열어 환경 변수를 다시 읽혀야 한다
- 같은 컴퓨터에서도 터미널 종류(PowerShell, Git Bash)마다 쓰는 명령 문법이 다르다