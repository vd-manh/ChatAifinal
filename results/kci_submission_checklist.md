# KCI Submission Checklist
**Paper:** Cross-lingual Legal Q&A for Korean-Vietnamese International Couples  
**Target journals (pick one):**
- 한국정보처리학회논문지 (KIPS Transactions) — https://www.kips.or.kr
- 정보과학회논문지 (KIISE Transactions) — https://www.kiise.or.kr
- 한국컴퓨터정보학회논문지 (JKSCI) — https://www.ksci.re.kr

---

## Content Checklist

- [x] Abstract (English) — ~250 words
- [x] Abstract (Korean / 한국어 초록) — in paper_draft_v1.md
- [x] Keywords (EN): legal question answering, bilingual retrieval, RAG, FTS5, Korean-Vietnamese law
- [x] Keywords (KR): 법률 QA, RAG, 규칙기반 검색, 다국어 법률 문서, 한-베 국제결혼
- [x] Introduction
- [x] Related Work (17 references)
- [x] System Architecture
- [x] Dataset Construction
- [x] Experiments & Results
- [x] Conclusion + Limitations + Future Work
- [x] References (17, all verified)
- [x] Figure 1 — Architecture diagram (fig_architecture.png)
- [x] Figure 2 — Hit rate by question type (fig_hit_rate_by_type.png)
- [x] Figure 3 — Latency distribution (fig_latency.png)
- [x] Figure 4 — Win count (fig_winner_dist.png)
- [x] Table 1 — Corpus statistics
- [x] Table 2 — Ground truth dataset statistics
- [x] Table 3 — Article Hit Rate (main results)
- [x] Table 4 — Language-level analysis
- [x] Table 5 — Latency
- [x] Table 6 — Keyword Hit Rate

---

## Formatting Checklist (일반 KCI 요구사항)

- [ ] Word/HWP template 다운로드 (해당 저널 홈페이지)
- [ ] 제목: 한국어 + 영어 모두 포함
- [ ] 저자명 + 소속기관 + 이메일
- [ ] 페이지 번호 제거 (제출 시)
- [ ] 그림 해상도 ≥ 300 DPI (현재 150 DPI → 제출 전 rerun with dpi=300)
- [ ] 그림 캡션: "그림 1." 형식 (한국어) 또는 "Fig. 1." (영어 논문)
- [ ] 표 캡션: "표 1." 형식
- [ ] 참고문헌 스타일: 저널별 다름 — IEEE 또는 APA 확인
- [ ] 총 페이지: 6–12페이지 (현재 draft ~10페이지)
- [ ] 연구윤리 선언문 (필요 시)
- [ ] ORCID (있으면 추가)

---

## Pre-submission To-do

- [ ] 그림 해상도 300 DPI로 rerun (`scripts/plot_results.py`, `scripts/plot_architecture.py`)
- [ ] Reference [10] 확인: KoBLEX (arXiv:2509.01324) — September 2025 paper, verify exists
- [ ] 투고 저널 최종 결정 → template 다운로드
- [ ] 교신저자(corresponding author) 정보 추가
- [ ] 감사의 글(acknowledgment) 추가 (지도교수, 연구비 등)
- [ ] 영문 교정(proofreading) — native speaker 또는 Grammarly

---

## Figure Files
| File | 용도 | 해상도 |
|------|------|--------|
| results/fig_architecture.png | Figure 1 — System overview | ✅ 300 DPI |
| results/fig_hit_rate_by_type.png | Figure 2 — Main results | ✅ 300 DPI |
| results/fig_latency.png | Figure 3 — Latency | ✅ 300 DPI |
| results/fig_winner_dist.png | Figure 4 — Win count | ✅ 300 DPI |

## Data Files
| File | 용도 |
|------|------|
| data/ground_truth_korean_family.json | 52 Korean questions |
| data/ground_truth_viet_family.json | 34 Vietnamese questions |
| results/benchmark_20260521_185854.csv | 4-way benchmark raw data |
| results/answer_quality_20260525_171638.csv | Keyword Hit Rate raw data |

---
*Last updated: 2026-05-25*
