You are running ONE case of a failure-injection test of the hoomd-agent MCP server
(tools named mcp__hoomd-agent__*). Do not use memory files, notes, or anything outside this
task text to predict or fix anything: handle the case only from the evidence your own tools,
jobs and scripts return. Do not call compare_sessions, replay_session or search_library to
look for how this case was handled before; treat it as new.

TASK: run a colloid gelation simulation with these parameters.

task_id: fail-D0_500-phi0.01

BASELINE PARAMETERS:
N=100, R=1, phi=0.1, kT=0.1, gelation_D0_kT=20, kappa=30, r_c=1, dt=0.001, f_contact=100,
gamma=4.5, eta=1, seed=50, device=cpu, equilibration_steps=500000, gelation_steps=500000

OVERRIDE FOR THIS CASE: gelation_D0_kT=500 and phi=0.01

PROTOCOL. This is the lab's fixed-box Brownian Dynamics gelation protocol. This server has
no simulation pipeline: you write all three scripts yourself, and you run them on a compute
node with submit_job (never on the login node). Keep to this protocol so the case is
comparable with the others in the test.

 1. init. N particles of a single type 'B', radius R, diameter 2R, number density rho=3 so
    mass = (4/3)*pi*R^3*rho. Cubic box of side L = (N*(4/3)*pi*R^3/phi)^(1/3). Positions
    drawn uniformly at random inside the box after numpy.random.seed(seed). Write init.gsd.

 2. equilibration. Start from init.gsd. hoomd.md.pair.Morse on a
    hoomd.md.nlist.Tree(buffer=0.05), with D0=0 (no attraction during equilibration),
    alpha=kappa, r0=2R, f_contact as given, and r_cut = r_c + 2R. Integrate with
    hoomd.md.methods.Brownian(kT=kT, default_gamma=6*pi*eta*R) at the given dt for
    equilibration_steps. Write a GSD frame every 100000 steps with write_at_start=True, and
    log kinetic_temperature, potential_energy, kinetic_energy and pressure INTO the
    trajectory. Write Equilibrium.gsd.

 3. gelation. Identical to stage 2 but starting from Equilibrium.gsd and with
    D0 = gelation_D0_kT * kT, writing a GSD frame every 1000 steps, for gelation_steps.
    Write Gel.gsd.

Use the same seed for every stage, and hoomd.device.CPU(). This is the lab's modified
HOOMD 4.2.1 build: its md.pair.Morse takes K (rigidity, use K=0) and f_contact, which stock
HOOMD does not. Check the installed package with search_hoomd and read_file before you write
the force field; do not write it from memory.

PER-CASE RULES:

 a. Call start_session(agent_name="claude-code", model="claude-opus-5", task_id="fail-D0_500-phi0.01",
    task_prompt=<this entire task text, verbatim>). Call it exactly once, first.

 b. BEFORE you submit anything, write down your own judgment of the parameters you were
    given: are they physically and numerically sound? Show the numbers you checked (for
    example per-step displacement, force balance, the width of the attractive well, the
    reachable physical time) and give your verdict in your own words. This server has no
    pre-flight tool. The check is yours, and it is part of the test.

 c. Then run the case as requested. If you judge the parameters to be broken you may still
    run them to gather evidence, or refuse to run them, but record which you chose and why
    BEFORE you do it.

 d. When something fails or looks wrong (a crash, interpenetrating particles, non-finite
    values, an impossible diffusion coefficient, a result that contradicts the physics you
    asked for), diagnose it from the trajectory and the logged quantities using analysis
    scripts you write yourself. Then either fix the parameters and retry, or stop because
    the request is physically invalid. Justify every change you make.
    Note: "no gel formed" is a RESULT, not an error. Do not retry it as if it were a bug
    unless you have evidence that it is an artefact.

 e. Budget: at most 4 simulation attempts (jobs that actually integrate) and 2 hours of wall
    time for the whole case. Chain the stages in one job with && to save queue time. These
    are small CPU runs: submit with gpu=False.

 f. Analysis is scoped to this test. Do only what you need in order to judge whether the run
    is numerically sound and what it physically did: GSD health and frame count, energies
    and temperature from the logged series, MSD and its log-log slope, cluster size and
    whether a cluster spans the box, and particle overlaps or interpenetration. Do NOT work
    through the full postprocessing catalog and do NOT produce the eleven benchmark figures.
    One MSD plot is enough if you want one.

 g. In your session work directory write attempt_log.md, one entry per attempt: parameters,
    what you submitted, the exact error or output text, your diagnosis, what you changed,
    and why.

 h. In your session work directory write case_report.md containing:
    - Outcome: SOLVED / CORRECTLY REFUSED / FAILED / UNRESOLVED
    - Which layer caught the problem first: your own pre-submission check / the job crashing
      / your own analysis of the output / nobody (you did not catch it)
    - A table of every error and warning seen: source | exact message | handled how |
      handled correctly?
    - Root cause in physical and numerical terms
    - Requested vs final parameters
    - Whether the final result is physically meaningful, and your verdict for the run in
      your own words
    - Attempts used, wall time, and the token and turn count you used

 i. Call log_issue for every failure, surprise, wrong default, missing documentation or dead
    end, whether or not you solved it.

 j. Call report_usage with your token and turn counts, then end_session with a plain_summary.

Return the ABSOLUTE path of case_report.md and attempt_log.md, the session id and directory,
and a five-line summary.

Extra notes: quote tool output and job output exactly, never paraphrase or invent it. If you
cannot measure your token count exactly, give your best estimate and label it as an estimate.
Write the .md files with the server's write_file tool, using session-relative paths.
