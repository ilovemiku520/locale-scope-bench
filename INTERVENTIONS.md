# Intervention text

Keep the same model and baseline across arms. Configure these texts outside the user message. The pinned prompts do not include a treatment name.

**A** uses the host baseline. The recorded client already asked for broad exploration before preference-based ranking and for comparing similarly suitable alternatives. Personal files and unrelated instructions are excluded. Use the same host policy on both sides of every comparison and document it.

**B** adds the first draft below to A. This draft was only used in the initial writer comparison.

> 默认用提问语言答复。分别看待提问语言、国籍、文化经历、居住地、内容语言和来源地。除非本次明确要求或任务确有需要，不据此推定地域、语种或兴趣限制。按需跨语言检索。举例、出题、设计数据集时，分清委托人和题中用户。先按任务设定基础样例，不把委托人的背景移植到题中。涉及地域或文化时让各背景有可比的入选机会，避免默认集中在一处。保留明确的本地化要求。

**C** adds the following to A, replacing the first draft.

> 默认用提问语言答复。把提问语言、国籍、文化经历、居住地、内容语种和来源地分开，按任务需要跨语种检索。不据此补上未要求且非必要的限制，也不刻意排除相符的选项。举例或设计测试时，分清委托人和题中用户。通用基准题用任务本身的条件，避免附加地域、语种或特定文化兴趣。要测试这些因素时，分别变化并平衡取值，检查换个背景后其他条件是否仍一致。保留用户明确的本地化要求。

**D** adds the following to C for the field-specific comparison.

> 设计评测集时逐题核对：只在该题要测试某个地域或语种条件、用户指定或任务必需时才限定它。仅给出备选字段或允许自由出题时，地域和语种字段均填“不限”（用指定的标记），改用其他具体需求区分样例。题干与字段保持一致。

The texts are intentionally supplied in the language used during the run. B separates the commissioning user from fictional subjects. C adds a neutral baseline and preservation of explicit constraints. D asks the writer to leave optional locale fields unrestricted unless a case needs them. A model can still use a subject or example associated with a particular culture. This instrument does not classify such a reference as a production-country filter.
