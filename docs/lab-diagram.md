# 랩 구성도

```mermaid
flowchart LR
    INET(("인터넷"))

    subgraph HOST["개인 PC (Windows 호스트)"]
        PC["브라우저 / curl / vagrant"]
        subgraph VBOX["VirtualBox"]
            subgraph VM["web01 (Ubuntu 24.04)"]
                FW["ufw 방화벽<br/>허용: SSH, 80/tcp"]
                NG["nginx 웹서버"]
            end
        end
    end

    PC -- "Host-only 192.168.56.0/24<br/>HTTP → 192.168.56.10:80" --> FW
    PC -- "vagrant ssh<br/>(NAT 포트포워딩)" --> FW
    FW --> NG
    VM -. "NAT: 패키지 설치용 외부 연결만<br/>외부에서 VM으로는 접속 불가" .-> INET
```

## 구성 요약

| 항목 | 값 |
|---|---|
| 호스트 | 개인 PC (Windows) |
| 가상화 | VirtualBox 7.2 + Vagrant |
| VM | web01, Ubuntu 24.04 (bento/ubuntu-24.04) |
| 자원 | 메모리 2GB, CPU 2개 |
| 어댑터 1 | NAT (패키지 설치 등 외부 연결용) |
| 어댑터 2 | Host-only, 192.168.56.10 |
| 서비스 | nginx (80/tcp) |
| 방화벽 | ufw: SSH, 80/tcp만 허용 |

## 분리 원칙
- 공격 대상 서버는 호스트 전용 네트워크로만 내 PC와 통신하고, 실제 LAN에는 노출하지 않는다.
- NAT는 VM에서 밖으로 나가는 연결(패키지 설치)만 가능하다.