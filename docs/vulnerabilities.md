# 취약점 목록

과제 기준 VULN_MODE=on(취약 모드) 상태에서 테스트합니다. `sudo toggle-vuln.sh on|off`로 전환합니다.

## 1. 약한 로그인 (시도 횟수 제한 없음)
- 위치: POST /login
- 공격 방법: 같은 계정에 비밀번호를 바꿔 가며 반복 요청 (무차별 대입)
- 남는 로그: app.log에 login_failed 이벤트가 같은 ip·username으로 짧은 시간에 연속
- 고치는 법: 같은 IP/계정의 실패 횟수를 세어 일정 횟수 이상이면 잠시 잠그기
- FLAG: FLAG{weak_login_no_rate_limit}

## 2. SQL 인젝션
- 위치: POST /login, username 입력값
- 공격 방법: 아이디 칸에 `' OR '1'='1' -- ` 입력
- 남는 로그: app.log에 sqli_attempt 이벤트로 실행된 SQL 문자열이 기록됨
- 고치는 법: 문자열을 SQL에 직접 끼워 넣지 않고 ? 자리표시자로 값만 전달 (안전 모드 적용됨)
- FLAG: FLAG{sql_injection_in_login}

## 3. 저장형 XSS
- 위치: POST /post/new, body 입력값 -> GET /post/<id>에서 출력
- 공격 방법: 게시글 본문에 `<script>...</script>` 입력 후 글 열어보기
- 남는 로그: app.log에 xss_attempt 이벤트
- 고치는 법: 저장 전에 <, > 등을 이스케이프하거나, 출력 시 |safe를 쓰지 않기 (안전 모드 적용됨)
- FLAG: FLAG{stored_xss_in_post_body}

## 4. 디렉터리 노출
- 위치: GET /uploads/
- 공격 방법: 주소를 직접 입력해 업로드 폴더 목록을 확인
- 남는 로그: nginx access.log에 /uploads/ 로의 GET 요청
- 고치는 법: nginx의 autoindex를 off로 설정 (toggle-vuln.sh off로 적용됨)
- FLAG: /uploads/flag.txt 안의 FLAG{directory_listing_exposed}

## 5. 파일 업로드 (확장자/이름 검사 없음)
- 위치: POST /upload
- 공격 방법: 허용되지 않는 형식(.html 등)의 파일을 그대로 업로드
- 남는 로그: app.log에 file_uploaded 이벤트 (mode: vuln)
- 고치는 법: 허용 확장자 목록으로 검사하고, secure_filename으로 파일 이름을 안전하게 변경 (안전 모드 적용됨)
- FLAG: FLAG{unrestricted_file_upload} (업로드 성공 메시지에 힌트로 표시)