\# blueteam-lab



Blue Team Quest 실습 랩: VirtualBox + Ubuntu 24.04 웹서버를 코드로 정의한 재현 가능한 환경.



\## 재구축 방법

git clone https://github.com/suwon-jang3869/blueteam-lab.git

cd blueteam-lab

vagrant up



\## 확인

부팅 후 30초 정도 기다린 뒤 실행:

curl.exe http://192.168.56.10



\## 구성

\- web01: Ubuntu 24.04 웹서버 (192.168.56.10)



\## 문서

\- docs/logs/: 문제 해결 로그


- [랩 구성도](docs/lab-diagram.md)
