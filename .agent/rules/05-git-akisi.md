<!-- Antigravity: Always On -->
> Git/GitHub çalışma akışı: dal, commit, PR, CI, etiket

# Git / GitHub Akışı
- Depo: GitHub (`dijital-hafiza-dedektifi`). Varsayılan dal `main`; doğrudan commit yok.
- Her faz için dal: `faz/XX-kisa-ad` (ör. `faz/03-veritabani`). Alt iş gerekiyorsa `faz/03-veritabani/migrasyon`.
- Commit: Conventional Commits, Türkçe açıklama. `feat(db): memory_items şemasını ekle`, `fix(ocr): karanlık tema ön işlemesi`,
  `test(search): Top-3 değerlendirme betiği`, `docs(roadmap): faz 4 TODO güncelle`, `chore(ci): pip-audit ekle`.
- Küçük ve sık commit (mantıksal bir adım = bir commit). Günde en az bir `git push`.
- PR başlığı `[Faz XX] Kısa başlık`; gövde `.github/PULL_REQUEST_TEMPLATE.md` şablonunu doldurur (DoD + 4 ilke kontrolü).
- CI (ruff, pytest, bandit, pip-audit) yeşil olmadan merge yok. Merge: squash. Sonra `git tag faz-XX-tamam` ve ROADMAP durumunu "✅" yap.
- Her faz için GitHub Issue + Milestone; PR `Closes #N` içerir. Ekip içi iş bölümü issue'da `assignee` ile görünür.
- Milestone etiketleri: `v0.1.0-mvp` (Gün 14, Faz 10 sonu), `v1.0.0` (Gün 21, Faz 15 sonu).
- Asla Git'e girmeyecekler: `data/`, `*.db`, `.env`, `.venv/`, model önbelleği, kişisel ekran görüntüsü.
- `gh` CLI girişli değilse DUR ve kullanıcıdan `gh auth login` yapmasını iste; kimlik bilgisi uydurma/isteme.
