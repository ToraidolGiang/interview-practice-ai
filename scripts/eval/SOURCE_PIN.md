# SOURCE_PIN

Bản Java nguồn đã port sang evalkit (R-I8). Chốt bằng `write_pin` khi người dùng duyệt bản mới;
`check-sync` chỉ đọc, không bao giờ ghi đè file này. Giới hạn: hash chỉ phát hiện file đổi, không phát hiện sửa logic khi nội dung file không đổi; Python port không tự đổi theo Java, lệch thì đối chiếu tay rồi chốt bản mới bằng write_pin.

- PROMPT_VERSION: prompt-v3
- RUBRIC_VERSION: rubric-v1.0
- SYSTEM_PROMPT_SHA256: 785d164898a6e5c1d369b9197644d3213b6003b3baaec66dafd9c8f106f3097f

## Java files (SHA-256 nội dung, CRLF chuẩn hóa thành LF)

- `service/ai/PromptBuilder.java`: 8562c5654824bb67042a906032196a930f56e7f3b017936866d1cdff5f5853a8
- `service/ai/GeminiLlmClient.java`: cbf57f74ac2337a86d44ef468c23dadb341a9ed348f394095577fd15654bb18b
- `service/ai/GroqChat.java`: b04d728a50b914a98ff61a6177f980886ee151c18b0166f630c5e1c218844ea7
- `service/scoring/CorrectnessCalculator.java`: c45c799b3123437e89f874fc22f7de2c117869f91b02e5a105080a5b94bbbba7
- `service/scoring/ScoreCalculator.java`: 8f5ac4cae6fd11142c122c8f9ce1ece174c2f684fa5dbbaa70175f756bf0eb51
- `service/scoring/RubricConfig.java`: a5f9067e57a0a0ba2dd95a3da436348c9de12b8858497245a78e4a4e12095973
- `service/scoring/QuoteValidator.java`: e09f862dfaa03f0c0d251ffc68a6efb68eddf5ed0a03af585de1b90eb6e3c723
- `service/ai/LlmScorer.java`: fddff3e1dbae5740bddf5c97d0a765e2654157ba5d7223ac0ed934786b3920da
- `service/scoring/ReferencePoints.java`: a889955c424980bab00cbf5783b686f7198b6ac152660da90bd1e4e86fea76b6
- `service/ai/LlmResultValidator.java`: 201ca78a583d85ee747b9fb1240dd50feed6540376aa95741f31f57c2a7324ed
- `service/ai/GeminiKnowledgeErrorDetector.java`: a11af0aa626cc221135cce5ee21cac7f5b79e72a8f02d546c11ce6bee955164c
