import unittest

from rts_pmf.hive_runtime import (
    SelfHealIncidentSignal,
    SkillUtilityGraph,
    SkillUtilityRecord,
    TokenPolicy,
    ZVecShadowSample,
    budget_decision,
    can_promote_critical_claim,
    can_summon_captain,
    default_agent_registry,
    default_policy_documents,
    default_swarm_policy,
    default_summon_policy,
    default_zvec_policy,
    is_model_allowed,
    run_self_heal_chain,
    should_expand_zvec_canary,
    should_promote_skill_patch,
    validate_agent_registry,
)


class HiveRuntimeTests(unittest.TestCase):
    def test_default_registry_has_nine_generals(self) -> None:
        records = default_agent_registry()
        self.assertEqual(len(records), 9)
        self.assertEqual(validate_agent_registry(records), [])
        self.assertTrue(all(r.rank == "S_RANK_MASTER_ORCHESTRATOR" for r in records))
        self.assertTrue(all(not r.health_check_enabled for r in records))

    def test_domain_locked_captain_summon(self) -> None:
        policy = default_summon_policy()
        self.assertTrue(can_summon_captain("igris", "koda", policy))
        self.assertFalse(can_summon_captain("igris", "vogue", policy))
        self.assertTrue(can_summon_captain("igris", "vogue", policy, override_authority="woo"))

    def test_critical_claim_requires_citation(self) -> None:
        self.assertFalse(can_promote_critical_claim([]))
        self.assertFalse(can_promote_critical_claim(["", "   "]))
        self.assertTrue(can_promote_critical_claim(["src-1"]))

    def test_zvec_canary_expansion_gate(self) -> None:
        policy = default_zvec_policy()
        healthy = ZVecShadowSample(
            overlap_ratio=0.91,
            latency_delta_ms=7.0,
            citation_quality_delta=0.02,
            p95_regression_pct=4.5,
        )
        degraded = ZVecShadowSample(
            overlap_ratio=0.70,
            latency_delta_ms=42.0,
            citation_quality_delta=-0.10,
            p95_regression_pct=21.0,
        )
        self.assertTrue(should_expand_zvec_canary(healthy, policy))
        self.assertFalse(should_expand_zvec_canary(degraded, policy))

    def test_skill_utility_identifies_underperforming(self) -> None:
        graph = SkillUtilityGraph()
        for i in range(3):
            graph.add(
                SkillUtilityRecord(
                    task_id=f"t_good_{i}",
                    general="beru",
                    skills_used=["source_validation"],
                    outcome_score=0.85,
                    latency_ms=250,
                    error_flag=False,
                    patch_candidate=False,
                    ts_unix=1_700_000_000 + i,
                )
            )
        for i in range(4):
            graph.add(
                SkillUtilityRecord(
                    task_id=f"t_bad_{i}",
                    general="reia",
                    skills_used=["humanizer"],
                    outcome_score=0.42,
                    latency_ms=600,
                    error_flag=True,
                    patch_candidate=True,
                    ts_unix=1_700_000_100 + i,
                )
            )
        self.assertIn("humanizer", graph.underperforming_skills())
        self.assertNotIn("source_validation", graph.underperforming_skills())

    def test_skill_patch_promotion_gate(self) -> None:
        self.assertFalse(should_promote_skill_patch(0.95, sample_size=4))
        self.assertFalse(should_promote_skill_patch(0.85, sample_size=12))
        self.assertTrue(should_promote_skill_patch(0.92, sample_size=12))

    def test_self_heal_chain_progression(self) -> None:
        unrecovered = run_self_heal_chain(
            signal=SelfHealIncidentSignal(
                incident_id="inc-1",
                component="woo-greed",
                recovered_stage=None,
                rollback_version="v2",
                reroute_target="beru",
            )
        )
        self.assertEqual(len(unrecovered), 5)
        self.assertEqual(unrecovered[-1].result, "learning_candidate_opened")
        recovered = run_self_heal_chain(
            signal=SelfHealIncidentSignal(
                incident_id="inc-2",
                component="woo-beru",
                recovered_stage=2,
                rollback_version=None,
                reroute_target=None,
            )
        )
        self.assertEqual(len(recovered), 2)
        self.assertEqual(recovered[-1].result, "recovered")

    def test_policy_documents_exposed(self) -> None:
        docs = default_policy_documents()
        self.assertIn("agent-registry.yaml", docs)
        self.assertIn("mission-policy.yaml", docs)
        self.assertIn("summon-policy.yaml", docs)
        self.assertIn("memory-policy.yaml", docs)
        self.assertIn("zvec-policy.yaml", docs)
        self.assertIn("objective-policy.yaml", docs)
        self.assertIn("token-policy.yaml", docs)
        self.assertIn("model-policy.yaml", docs)
        self.assertIn("chrome-ai-policy.yaml", docs)
        self.assertIn("tool-routing-policy.yaml", docs)
        self.assertIn("source-tier-policy.yaml", docs)
        self.assertIn("retrieval-policy.yaml", docs)
        self.assertIn("ensemble-policy.yaml", docs)
        self.assertIn("swarm-policy.yaml", docs)
        self.assertIn("cost-gates.yaml", docs)
        self.assertIn("web-browsing-policy.yaml", docs)
        self.assertEqual(
            docs["agent-registry.yaml"]["main_agent_profile"]["rank"],
            "GOD_LEVEL_S_RANK_MASTER_VIRTUOSO",
        )

    def test_gemini_15_pro_is_blocked(self) -> None:
        policy = default_policy_documents()["model-policy.yaml"]
        from rts_pmf.hive_runtime import ModelPolicy

        model_policy_obj = ModelPolicy(**policy)
        self.assertFalse(is_model_allowed("gemini-1.5-pro", model_policy_obj))
        self.assertFalse(is_model_allowed("Gemini 1.5 Pro Experimental", model_policy_obj))
        self.assertTrue(is_model_allowed("qwen3:8b", model_policy_obj))
        self.assertTrue(is_model_allowed("gemini-2.5-flash", model_policy_obj))

    def test_budget_guard_blocks_noncritical_over_cap(self) -> None:
        policy = TokenPolicy(
            daily_budget_tokens=10000,
            daily_budget_usd=10.0,
            per_task_cap_tokens=3000,
            reserve_pct=0.1,
            degrade_modes={"A": "cheaper_route", "B": "reduced_context_cache_first", "C": "queue_non_critical"},
        )
        blocked = budget_decision(
            tokens_used_today=0,
            usd_used_today=0.0,
            estimated_tokens=5000,
            token_policy=policy,
            is_critical=False,
        )
        self.assertFalse(blocked.allowed)
        self.assertEqual(blocked.degrade_mode, "queue_non_critical")

    def test_budget_guard_allows_critical_with_degrade(self) -> None:
        policy = TokenPolicy(
            daily_budget_tokens=1000,
            daily_budget_usd=1.0,
            per_task_cap_tokens=500,
            reserve_pct=0.1,
            degrade_modes={
                "A": "cheaper_route",
                "B": "reduced_context_cache_first",
                "C": "queue_non_critical",
                "D": "critical_accuracy_override",
            },
        )
        decision = budget_decision(
            tokens_used_today=950,
            usd_used_today=0.95,
            estimated_tokens=400,
            token_policy=policy,
            is_critical=True,
        )
        self.assertTrue(decision.allowed)
        self.assertEqual(decision.degrade_mode, "critical_accuracy_override")

    def test_reliability_first_swarm_cap_is_30(self) -> None:
        policy = default_swarm_policy()
        self.assertEqual(policy.max_agents, 30)
        self.assertTrue(policy.ramp_stages)
        self.assertTrue(all(int(stage["max_agents"]) <= 30 for stage in policy.ramp_stages))
        self.assertEqual([int(stage["min_queue_depth"]) for stage in policy.ramp_stages], [0, 24, 48])
        self.assertGreaterEqual(policy.spawn_gates.get("min_success_rate", 0.0), 0.95)
        self.assertGreaterEqual(int(policy.spawn_gates.get("min_soak_ticks", 0)), 12)


if __name__ == "__main__":
    unittest.main()
