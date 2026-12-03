"""Executable registry. Transitions with guards live in Engine, not in LLM output."""
from dataclasses import dataclass


@dataclass(frozen=True)
class GateSpec:
    title: str
    approve: str
    reject: str
    modify: str
    requirement: str


GATES = {
    # Approve proceeds with the answers given and the listed assumptions; modify/reject ask the Collector to revise.
    "req.clarify": GateSpec("Stakeholder answers", "req.model", "req.collect", "req.collect", "REQ-01"),
    "req.check": GateSpec("Human requirements checker", "req.document", "req.collect", "req.collect", "REQ-02"),
    "design.direction": GateSpec("Human architectural direction", "design.refine", "design.explore", "design.refine", "DES-02"),
    "design.decision": GateSpec("Human architectural decision", "design.record", "design.refine", "design.refine", "DES-02"),
    "dev.plan_review": GateSpec("Development checkpoint 1: approach and evaluation scope", "dev.implement_a", "dev.plan_a", "dev.plan_a", "DEV-01"),
    "dev.final": GateSpec("Development checkpoint 2: comparative decision", "dev.merge", "dev.plan_a", "dev.implement_a", "DEV-05"),
    "test.plan_review": GateSpec("Testing 3: human plan review", "test.propose", "test.prepare", "test.prepare", "TST-01"),
    "test.policy": GateSpec("Testing 5: human and policy permission", "test.execute", "test.propose", "test.propose", "TST-02"),
    "test.verify": GateSpec("Testing 10: human verification and sign-off", "test.done", "test.prepare", "test.prepare", "TST-04"),
    "deploy.manual": GateSpec("Human-controlled deployment record", "review.prepare", "deploy.assist", "deploy.assist", "DEP-01"),
    "review.feedback": GateSpec("Stakeholder demonstration and feedback", "review.closed", "review.prepare", "review.prepare", "REV-01"),
}

WORKFLOWS = {
    "requirements": ["req.collect", "req.clarify", "req.model", "req.check", "req.document"],
    "design": ["design.explore", "design.direction", "design.refine", "design.decision", "design.record"],
    "development": ["dev.plan_a", "dev.plan_b", "dev.plan_review", "dev.implement_a", "dev.implement_b", "dev.evaluate", "dev.review_a", "dev.review_b", "dev.final", "dev.merge"],
    "testing": ["test.context", "test.prepare", "test.plan_review", "test.propose", "test.policy", "test.execute", "test.summarize", "test.log", "test.completion", "test.verify", "test.done"],
    "deployment": ["deploy.assist", "deploy.manual"],
    "review": ["review.prepare", "review.feedback", "review.closed"],
}
STATES = {s for workflow in WORKFLOWS.values() for s in workflow}
TEST_STAGES = {s: i + 1 for i, s in enumerate(WORKFLOWS["testing"])}

# Plain-language guide for the control room. It explains; it never authorizes.
# STEPS: state -> (who acts, what is happening while it runs).
STEPS = {
    "req.collect": ("Collector agent", "Organizing your goal into numbered requirements, acceptance criteria and stated assumptions"),
    "req.clarify": ("You", "Answer the Collector's blocking questions"),
    "req.model": ("Modeler agent", "Turning the requirements into a model: entities, relationships, constraints and the external interface"),
    "req.check": ("You", "Check the requirements model before it becomes the SRS"),
    "req.document": ("Documenter agent", "Writing the SRS overview and glossary around your approved model"),
    "design.explore": ("Architect agent", "Searching the pattern catalog and comparing candidate architectures"),
    "design.direction": ("You", "Pick or correct an architectural direction"),
    "design.refine": ("Refiner agent", "Refining the chosen direction using your feedback"),
    "design.decision": ("You", "Make the architecture decision recorded in the ADR"),
    "design.record": ("Engine", "Recording your decision as an Architecture Decision Record"),
    "dev.plan_a": ("Planner A", "Writing implementation plan A and its acceptance tests"),
    "dev.plan_b": ("Planner B", "Independently writing plan B and its boundary-case tests"),
    "dev.plan_review": ("You", "Choose the approach and authorize sandboxed checks"),
    "dev.implement_a": ("Implementer A", "Writing candidate A against the approved approach and locked tests"),
    "dev.implement_b": ("Implementer B", "Independently writing candidate B"),
    "dev.evaluate": ("Docker sandbox", "Running static analysis and the locked tests on both candidates"),
    "dev.review_a": ("Reviewer A", "Comparing both candidates for correctness and observed failures"),
    "dev.review_b": ("Reviewer B", "Independently comparing both candidates for maintainability and risk"),
    "dev.final": ("You", "Pick the candidate to merge, or request corrections"),
    "dev.merge": ("Engine", "Merging your chosen candidate into the canonical source"),
    "test.context": ("Engine", "Capturing source, SRS, ADR and sandbox environment for testing"),
    "test.prepare": ("Test planner agent", "Drafting the test objective and extra independent tests"),
    "test.plan_review": ("You", "Approve the test plan, or respond to an intervention signal"),
    "test.propose": ("Test proposer agent", "Choosing the next check to run"),
    "test.policy": ("You", "Permit the exact check the agent proposed"),
    "test.execute": ("Docker sandbox", "Running the permitted check"),
    "test.summarize": ("Summarizer agent", "Explaining the raw results"),
    "test.log": ("Engine", "Logging the action and deciding whether to continue, escalate or request completion"),
    "test.completion": ("Completion agent", "Assembling the evidence-based completion request"),
    "test.verify": ("You", "Verify the evidence and sign off testing"),
    "test.done": ("Engine", "Recording the testing sign-off"),
    "deploy.assist": ("Deployment assistant", "Writing deployment and rollback instructions (text only)"),
    "deploy.manual": ("You", "Deploy manually, or defer, and record what you did"),
    "review.prepare": ("Review facilitator", "Preparing demo steps and questions for stakeholders"),
    "review.feedback": ("You", "Record stakeholder feedback; close or start another iteration"),
    "review.closed": ("Done", "This iteration is closed"),
}

# CHECKPOINTS: what the human is asked, what to look for, and what each action does.
CHECKPOINTS = {
    "req.clarify": {
        "ask": "The Collector needs answers to a few questions that change scope or interfaces. Answer what you can.",
        "look_for": ["Each question is genuinely blocking, not something a sensible default would settle",
                     "The listed assumptions are acceptable defaults"],
        "approve": "Proceed to modeling with your answers. Unanswered questions become assumptions you can still correct at the requirements check.",
        "modify": "Send your answers back to the Collector so it revises the requirements first.",
        "reject": "Send the requirements back to the Collector to start over with your feedback.",
    },
    "req.check": {
        "ask": "Is this the right set of requirements? Approving turns this exact model into the SRS that design and development build on.",
        "look_for": ["Every requirement has testable acceptance criteria", "Assumptions are concrete defaults you agree with",
                     "The external interface (files, commands, formats) is what you want", "Nothing important is missing"],
        "approve": "Accept the model exactly as shown. Your note is recorded and passed to later agents, but it does not edit the model.",
        "modify": "Have the Collector and Modeler revise the requirements with your corrections, then check again.",
        "reject": "Return to requirements collection with your feedback.",
    },
    "design.direction": {
        "ask": "Which architectural direction should the Refiner develop?",
        "look_for": ["The option fits the scale of the problem", "Tradeoffs are honest", "The public interface described is the one you want"],
        "approve": "Refine the selected option, then ask you for the final decision.",
        "modify": "Refine using your written direction instead of a listed option.",
        "reject": "Explore the catalog again for different options.",
    },
    "design.decision": {
        "ask": "Make the architecture decision. Your choice and reasoning are recorded in the ADR.",
        "look_for": ["The refined option states the concrete interface both implementations will share", "Consequences are acceptable"],
        "approve": "Record the selected option as the accepted ADR and start development planning.",
        "modify": "Refine again with your feedback, then return to the direction checkpoint.",
        "reject": "Refine again with your feedback, then return to the direction checkpoint.",
    },
    "dev.plan_review": {
        "ask": "Two planners proposed approaches independently. Pick the approach both implementers follow, and authorize sandboxed checks.",
        "look_for": ["Both test suites agree on file names, function/CLI interface and data formats: both are locked for BOTH implementations",
                     "Tests check required behavior, not incidental wording", "The approach matches the ADR"],
        "approve": "Lock both test suites, have two implementers write independent candidates, then run the fixed checks on each in the sandbox.",
        "modify": "Have both planners re-plan with your corrections.",
        "reject": "Have both planners re-plan with your feedback.",
    },
    "dev.final": {
        "ask": "Compare the two candidates and their measured results. Pick the one to merge, or ask for corrections.",
        "look_for": ["Only a candidate whose checks passed can be merged", "The reviewers' failures and risks", "The source diff"],
        "approve": "Merge the selected candidate into the canonical source and start testing.",
        "modify": "Both implementers try again with your corrections and their own test failures; checks rerun in the sandbox.",
        "reject": "Go back to planning for a different approach.",
    },
    "test.plan_review": {
        "ask": "Review the test plan and any extra tests the agent wants to add. If an intervention signal is shown, decide how to proceed.",
        "look_for": ["Extra tests check behavior the SRS actually requires", "Any intervention signal (failure, low confidence, change) is understood"],
        "approve": "Continue: the agent proposes the next check, or the reviewed action goes to permission.",
        "modify": "Re-draft the test plan with your corrections.",
        "reject": "Re-draft the test plan with your feedback.",
    },
    "test.policy": {
        "ask": "The agent wants to run one fixed check in the sandbox. Permit this exact check?",
        "look_for": ["Policy allows the recipe", "It runs on the displayed code bundle"],
        "approve": "Run this exact check once in the Docker sandbox.",
        "modify": "Ask the agent to propose a different check.",
        "reject": "Ask the agent to propose a different check.",
    },
    "test.verify": {
        "ask": "Testing evidence is complete. Verify the raw results and sign off.",
        "look_for": ["Static analysis and tests passed on the current bundle", "The completion request does not overstate the evidence"],
        "approve": "Sign off testing and move to deployment assistance.",
        "modify": "Re-plan testing with your corrections.",
        "reject": "Re-plan testing with your feedback.",
    },
    "deploy.manual": {
        "ask": "This app never deploys. Deploy yourself using the instructions, or defer, then record what happened.",
        "look_for": ["Instructions and rollback steps make sense for your environment"],
        "approve": "Record your deployment (or deferral) and prepare the stakeholder review.",
        "modify": "Have the assistant rewrite the instructions with your corrections.",
        "reject": "Have the assistant rewrite the instructions.",
    },
    "review.feedback": {
        "ask": "Demo the result to stakeholders and record their real feedback. Then close the iteration or start another one.",
        "look_for": ["Feedback comes from people, not the agent"],
        "approve": "Close the iteration, or start a new iteration with new requirements.",
        "modify": "Have the facilitator re-prepare the demo.",
        "reject": "Have the facilitator re-prepare the demo.",
    },
}
