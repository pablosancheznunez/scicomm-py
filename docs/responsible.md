# Responsible use

* **Terms and access.** TikTok's Research API and Meta's Content Library
  require an approved application and forbid sharing raw data; YouTube's API
  terms limit how long data may be stored. scicomm reads what you are allowed
  to collect and does not download videos.
* **People.** Most accounts belong to private individuals. Pseudonymise before
  sharing (`sc.pseudonymise(posts, salt=..., keep=[public institutions])`),
  report aggregates, and do not quote posts that could identify their authors
  without a reason your ethics review accepts.
* **Models.** Sending posts or images to a model provider is a disclosure to a
  third party. Local models (`openai_asker(..., base_url=sc.OLLAMA)`) keep data
  on your computer and make the study reproducible.
* **Measurements, not judgements.** Lexicons, rules and model codes must be
  validated against people (`sc.evaluate()`) and reported with the codebook
  version, the model and its settings.
* **Samples, not censuses.** Platform search depends on ranking and changes
  over time; queries and retrieval times are in every row.
