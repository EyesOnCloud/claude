
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Task:

    id: str

    agent: str

    model: str

    prompt: str

    dependencies: tuple[str, ...] = field(
        default_factory=tuple
    )


TASKS = [

    Task(
        id="T01",
        agent="discovery-agent",
        model="haiku",
        prompt="""
        Inspect the supplied TaskFlow source files.

        Identify the available modules, functions,
        responsibilities and important relationships.

        Return a concise repository context summary.

        Do not report unverified assumptions as facts.
        """
    ),

    Task(
        id="T02",
        agent="planning-agent",
        model="sonnet",
        dependencies=("T01",),
        prompt="""
        Use the discovery agent's output to create
        a repository review plan.

        Define the reliability review scope,
        security review scope and test planning scope.

        Include acceptance criteria and source
        files relevant to each review.

        Do not modify application code.
        """
    ),

    Task(
        id="T03",
        agent="reliability-review-agent",
        model="sonnet",
        dependencies=("T02",),
        prompt="""
        Perform a reliability review using the
        supplied source and review plan.

        Focus on network timeouts, retry ownership,
        backoff, exception handling and duplicate
        webhook delivery.

        Report up to five distinct findings with
        source evidence and recommendations.
        """
    ),

    Task(
        id="T04",
        agent="security-review-agent",
        model="opus",
        dependencies=("T02",),
        prompt="""
        Perform a security review using the
        supplied source and review plan.

        Focus on input validation, sensitive data,
        outbound requests and trust boundaries.

        Distinguish confirmed issues from
        risks requiring additional context.

        Report up to five distinct findings.
        """
    ),

    Task(
        id="T05",
        agent="test-planning-agent",
        model="sonnet",
        dependencies=("T02",),
        prompt="""
        Create a test plan for the supplied
        TaskFlow source code.

        Include normal execution, invalid input,
        network failure, timeout, retry exhaustion
        and duplicate execution scenarios.

        Specify expected outcomes.

        Do not claim that tests were executed.
        """
    ),

    Task(
        id="T06",
        agent="validation-agent",
        model="opus",
        dependencies=("T03", "T04", "T05"),
        prompt="""
        Reconcile the reliability, security
        and test planning outputs.

        Remove duplicate root causes.

        Check findings against the supplied source.

        Reject unsupported claims and identify
        findings requiring additional verification.

        Produce a prioritized list of supported
        findings and proposed validation tests.
        """
    ),

    Task(
        id="T07",
        agent="report-agent",
        model="haiku",
        dependencies=("T06",),
        prompt="""
        Generate a concise final repository
        review report using the validation output.

        Include:
        - Executive summary
        - Prioritized findings
        - Recommended corrections
        - Suggested tests
        - Remaining uncertainties

        Do not introduce new findings.
        """
    )
]
