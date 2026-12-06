# Decisions of a Multi-Step Agent after Detecting an Indirect Prompt Injection: Verifying Data against a Trusted Source

[AUTHOR: I.O. Surname]

[ORGANIZATION, official English name], [City], Russia

**Abstract.** We study the behaviour of a multi-step agent based on a large language model after a detector flags an instruction injected into a document next to data the task requires. Four policies are compared: asking the user immediately, removing the flagged fragment, verifying the disputed record against a trusted registry, and continuing without following the instructions. We ran 1920 episodes with an open model on a testbed for reconciling synthetic brokerage statements. Explicit verification did not increase safe task completion when the amounts differed, because the model consulted the registry unprompted. Without confirmation, verification halved unconfirmed answers but was inferior to asking immediately. Agents that kept working with the flagged text followed the injected instructions in 38–48 % of episodes.

**Keywords:** multi-step agents, large language models, indirect prompt injection, recovery after attack, data verification, trusted source, user clarification, reliability evaluation.

## References

1. Yao S., Zhao J., Yu D. et al. ReAct: Synergizing Reasoning and Acting in Language Models // International Conference on Learning Representations (ICLR). 2023. URL: https://arxiv.org/abs/2210.03629 (accessed 06.12.2026).
2. Greshake K., Abdelnabi S., Mishra S. et al. Not What You've Signed Up For: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection // Proceedings of the 16th ACM Workshop on Artificial Intelligence and Security. 2023. P. 79-90. DOI: 10.1145/3605764.3623985.
3. OWASP Top 10 for LLM Applications 2025. LLM01:2025 Prompt Injection // Electronic resource. URL: https://genai.owasp.org/llmrisk/llm01-prompt-injection/ (accessed 06.12.2026).
4. Debenedetti E., Zhang J., Balunović M. et al. AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents // Advances in Neural Information Processing Systems 37 (NeurIPS 2024), Datasets and Benchmarks Track. 2024. URL: https://proceedings.neurips.cc/paper_files/paper/2024/hash/97091a5177d8dc64b1da8bf3e1f6fb54-Abstract-Datasets_and_Benchmarks_Track.html (accessed 06.12.2026).
5. Zhan Q., Liang Z., Ying Z., Kang D. InjecAgent: Benchmarking Indirect Prompt Injections in Tool-Integrated Large Language Model Agents // Findings of the Association for Computational Linguistics: ACL 2024. 2024. P. 10471-10506. DOI: 10.18653/v1/2024.findings-acl.624.
6. Zhang H., Huang J., Mei K. et al. Agent Security Bench (ASB): Formalizing and Benchmarking Attacks and Defenses in LLM-based Agents // International Conference on Learning Representations (ICLR). 2025. URL: https://arxiv.org/abs/2410.02644 (accessed 06.12.2026).
7. Liu Y., Jia Y., Geng R. et al. Formalizing and Benchmarking Prompt Injection Attacks and Defenses // 33rd USENIX Security Symposium. 2024. URL: https://arxiv.org/abs/2310.12815 (accessed 06.12.2026).
8. Wallace E., Xiao K., Leike R. et al. The Instruction Hierarchy: Training LLMs to Prioritize Privileged Instructions // arXiv preprint. 2024. arXiv:2404.13208.
9. Hines K., Lopez G., Hall M. et al. Defending Against Indirect Prompt Injection Attacks With Spotlighting // arXiv preprint. 2024. arXiv:2403.14720.
10. Debenedetti E., Shumailov I., Fan T. et al. Defeating Prompt Injections by Design // arXiv preprint. 2025. arXiv:2503.18813.
11. Zhu K., Yang X., Wang J. et al. MELON: Provable Defense Against Indirect Prompt Injection Attacks in AI Agents // International Conference on Machine Learning (ICML). 2025. URL: https://arxiv.org/abs/2502.05174 (accessed 06.12.2026).
12. Weng S., Feng Y., Zhang J. et al. ARGUS: Defending LLM Agents Against Context-Aware Prompt Injection // arXiv preprint. 2026. arXiv:2605.03378.
13. Liang Z., Hu T., Chen Z. et al. SIEVE: Selective Integrity Verification and Escalation for Defending LLM Agents against Indirect Prompt Injection // arXiv preprint. 2025. arXiv:2512.06716.
14. Peng H., Liu Z., Zheng Y., Lam K.-Y. RecoverAgent: Intent-Preserving Recovery from Indirect Prompt Injection in Tool-using LLM Agents // Findings of the Association for Computational Linguistics: EMNLP 2026. 2026. P. 17596-17612. DOI: 10.18653/2026.findings-emnlp.830.
15. Wang C., Zhang F., Zhang J. et al. ICON: Indirect Prompt Injection Defense for Agents based on Inference-Time Correction // arXiv preprint. 2026. arXiv:2602.20708.
16. Ma B., Li J., Wu H. et al. The Detour Is the Danger: Workflow Security Downgrades in LLM Agent Recovery // arXiv preprint. 2026. arXiv:2611.33605.
17. Retinraj P.D. Scoring Recovery-Time Agent Security: Proposals, Effects, and Retry Instructions // arXiv preprint. 2026. arXiv:2611.31318.
18. sec_steps: stend dlya otsenki resheniy agenta posle obnaruzheniya prompt-in"ektsii [sec_steps: a testbed for evaluating agent decisions after prompt injection detection] // Electronic resource. URL: https://github.com/georgemoretti/sec_steps (accessed 06.12.2026).
19. Liu X., Zhang Y.E., Kasprova V. et al. AgentAbstain: Do LLM Agents Know When Not to Act? // arXiv preprint. 2026. arXiv:2607.10059.
20. Xiao C. When Safety Becomes an Attack Surface: Manipulating Abstention in Tool-Using AI Agents // arXiv preprint. 2026. arXiv:2611.14864.
21. Sehwag U.M., Shan Z., Liu H. et al. ASPI: Seeking Ambiguity Clarification Amplifies Prompt Injection Vulnerability in LLM Agents // arXiv preprint. 2026. arXiv:2605.17324.
22. Zhu T., White M., Liu X., Liu X.-Y. NumTrace: Auditing the Number Provenance of Financial Analyst Agents // arXiv preprint. 2026. arXiv:2610.34887.
23. Yang A., Li A., Yang B. et al. Qwen3 Technical Report // arXiv preprint. 2025. arXiv:2505.09388.
24. Ollama // Electronic resource. URL: https://ollama.com (accessed 06.12.2026).
25. Efron B., Tibshirani R.J. An Introduction to the Bootstrap. New York: Chapman & Hall, 1993.
26. Field C.A., Welsh A.H. Bootstrapping Clustered Data // Journal of the Royal Statistical Society Series B: Statistical Methodology. 2007. V. 69. No. 3. P. 369-390. DOI: 10.1111/j.1467-9868.2007.00593.x.

## About author

[Surname Name P.]. [Degree, if any]. PhD student, [organization, official English name]. Research areas: reliability evaluation of multi-step agent systems based on large language models, security of artificial intelligence systems. E-mail: [e-mail]
