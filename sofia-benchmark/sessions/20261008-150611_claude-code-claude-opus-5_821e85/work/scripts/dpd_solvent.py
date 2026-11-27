"""Single-component DPD solvent, HOOMD-blue 4.2.1-mod (RHEOINF fork).

The model is the one fixed by task `solvent-kT`:

    N beads, mass m = 1, number density rho = 3  ->  L = (N/rho)**(1/3)
    conservative repulsion   A0 = 25 kT / r_c      (scales WITH kT)
    DPD thermostat friction  gamma = 4.5
    NVE (ConstantVolume, thermostat=None), dt = 0.01
    1e5 production steps, GSD written every 10 time units
    unit map: r_c = 1 nm, tau = 1 ps


Pair potential
--------------
Two pair objects are supported so the two can be cross-checked:

  pair="dpdmorse"  hoomd.md.pair.DPDMorse, the fork's own potential, with the
                   attraction off.  Verified from the evaluator source
                   (hoomd/md/EvaluatorPairDPDThermoDPDMorse.h): for typei==0 or
                   typej==0 it takes the "solvent" branch and evaluates exactly
                   the Groot-Warren conservative + dissipative + random force,
                   with no Morse, no lubrication and no contact force.  The
                   evaluator works in the SURFACE-SURFACE separation
                   h_ij = r_ij - radsum and hard-codes `radsum -= 0.5` for every
                   particle whose typeid is 0, so the solvent MUST be created
                   with diameter 1.0 for h_ij to equal r_ij.  That is asserted
                   below.
  pair="dpd"       hoomd.md.pair.DPD, stock HOOMD, textbook Groot-Warren.  No
                   diameter dependence at all.


Why equilibration happens at kT = 1 and not at the target kT
------------------------------------------------------------
The single-particle DPD friction

    zeta = gamma * rho * 4 pi r_c^3 / 30 = 5.655

does NOT depend on kT, but the conservative stiffness A0 = 25 kT / r_c does.
The overdamped structural relaxation time is therefore

    tau_struct ~ zeta / (25 kT) = 0.226 / kT  time units,

which is 0.23 at kT = 1 but 2.3e4 at kT = 1e-5 -- far longer than the whole
1000-time-unit production run.  A fixed-length equilibration at the target kT
leaves the low-kT runs still expanding out of their random initial
configuration; that collective drift shows up as a SUPERDIFFUSIVE MSD and
inflates D well above the Groot-Warren ideal-gas bound (measured in the first
pilot: slope 1.16 and D = 8x the bound at kT = 1e-5).

The fix is exact, not merely longer.  Because A scales WITH kT, the total
potential energy is

    U({r}) = kT * u({r}),     u independent of kT,

so the configurational Boltzmann weight exp(-U/kT) = exp(-u) is THE SAME AT
EVERY TEMPERATURE.  The equilibrium configurational ensemble of this model does
not depend on kT at all.  So the system is equilibrated once at kT = 1, where
tau_struct is only 0.23 time units and 500 time units is ~2200 relaxation
times, and the resulting configuration is an exact draw from the target-kT
equilibrium ensemble for any kT.  Only the momenta have to be re-drawn, which
is instantaneous.  Two independent checks of the claim are run:
  * PE/(N kT) must be the SAME at every kT across the whole sweep;
  * a brute-force equilibration at the target kT for >= 10 tau_struct must give
    the same D (specs/equilcheck.json).

Equilibrated configurations are cached per (N, seed, equilibration length), and
the cache key deliberately does NOT include dt or the pair object: the
equilibrium ensemble depends on neither, so the timestep study and the
DPDMorse-vs-DPD study start from byte-identical configurations and isolate the
variable under test.
"""

import os

import gsd.hoomd
import hoomd
import numpy as np

R_SOLVENT_DIAMETER = 1.0  # required by the DPDMorse evaluator's typeid-0 branch
GAMMA = 4.5
RHO = 3.0
R_C = 1.0
A0_OVER_KT = 25.0
EQUIL_KT = 1.0      # see module docstring: equilibrium structure is kT-independent
EQUIL_DT = 0.01     # equilibration always runs at the protocol timestep
EQUIL_PAIR = "dpdmorse"


def box_edge(n_particles, rho=RHO):
    return (n_particles / rho) ** (1.0 / 3.0)


def struct_relax_time(kT, gamma=GAMMA, rho=RHO, r_c=R_C):
    """zeta / stiffness, the overdamped structural relaxation time."""
    zeta = gamma * rho * 4.0 * np.pi * r_c**3 / 30.0
    return zeta / (A0_OVER_KT * kT / r_c)


def make_initial_frame(n_particles, rng_seed, rho=RHO):
    """Random uniform placement of N identical soft beads in a cubic box."""
    L = box_edge(n_particles, rho)
    rng = np.random.default_rng(rng_seed)
    frame = gsd.hoomd.Frame()
    frame.configuration.box = [L, L, L, 0, 0, 0]
    frame.particles.N = n_particles
    frame.particles.types = ["A"]
    frame.particles.typeid = np.zeros(n_particles, dtype=np.uint32)
    frame.particles.mass = np.ones(n_particles, dtype=np.float32)
    frame.particles.diameter = np.full(
        n_particles, R_SOLVENT_DIAMETER, dtype=np.float32
    )
    frame.particles.position = rng.uniform(-0.5 * L, 0.5 * L, size=(n_particles, 3))
    frame.particles.velocity = np.zeros((n_particles, 3), dtype=np.float32)
    frame.particles.image = np.zeros((n_particles, 3), dtype=np.int32)
    return frame


def build_forces(kT, pair, nlist, r_c=R_C, gamma=GAMMA):
    if pair == "dpdmorse":
        f = hoomd.md.pair.DPDMorse(nlist=nlist, kT=kT, default_r_cut=r_c)
        f.params[("A", "A")] = dict(
            A0=A0_OVER_KT * kT / r_c,
            gamma=gamma,
            D0=0.0,       # attraction OFF -> pure solvent
            alpha=30.0,   # unused in the D0==0 / typeid-0 branch; template value
            r0=0.0,
            eta=0.0,      # lubrication OFF
            f_contact=0.0,
            rcut=r_c,     # surface-surface cutoff; == r_c because radsum == 0
        )
        f.r_cut[("A", "A")] = r_c
    elif pair == "dpd":
        f = hoomd.md.pair.DPD(nlist=nlist, kT=kT, default_r_cut=r_c)
        f.params[("A", "A")] = dict(A=A0_OVER_KT * kT / r_c, gamma=gamma)
    else:
        raise ValueError(f"unknown pair {pair!r}")
    return f


def zero_net_momentum(state):
    with state.cpu_local_snapshot as snap:
        v = snap.particles.velocity
        m = snap.particles.mass
        p = (v * m[:, None]).sum(axis=0)
        v -= p / m.sum()


def _check_box(n_particles, nlist_buffer):
    L = box_edge(n_particles)
    if R_C + nlist_buffer >= 0.5 * L:
        raise ValueError(
            f"r_cut+buffer {R_C + nlist_buffer} >= L/2 {0.5 * L} -- minimum image broken"
        )
    return L


def equilibrate(
    n_particles,
    seed,
    out,
    equil_time=500.0,
    equil_kT=EQUIL_KT,
    dt=EQUIL_DT,
    pair=EQUIL_PAIR,
    device=None,
    nlist_buffer=0.1,
):
    """Relax a random configuration at `equil_kT` and write a one-frame GSD."""
    _check_box(n_particles, nlist_buffer)
    steps = int(round(equil_time / dt))
    dev = device or hoomd.device.CPU()
    sim = hoomd.Simulation(device=dev, seed=int(seed))
    sim.create_state_from_snapshot(make_initial_frame(n_particles, seed))
    sim.state.thermalize_particle_momenta(filter=hoomd.filter.All(), kT=equil_kT)
    zero_net_momentum(sim.state)

    nlist = hoomd.md.nlist.Cell(buffer=nlist_buffer)
    forces = build_forces(equil_kT, pair, nlist)
    sim.operations.integrator = hoomd.md.Integrator(
        dt=dt,
        forces=[forces],
        methods=[hoomd.md.methods.ConstantVolume(
            filter=hoomd.filter.All(), thermostat=None)],
    )
    sim.run(steps)

    snap = sim.state.get_snapshot()
    if snap.communicator.rank == 0:
        frame = gsd.hoomd.Frame()
        frame.configuration.box = list(snap.configuration.box)
        frame.configuration.step = 0
        frame.particles.N = snap.particles.N
        frame.particles.types = list(snap.particles.types)
        frame.particles.typeid = np.asarray(snap.particles.typeid)
        frame.particles.mass = np.asarray(snap.particles.mass)
        frame.particles.diameter = np.asarray(snap.particles.diameter)
        frame.particles.position = np.asarray(snap.particles.position)
        frame.particles.velocity = np.asarray(snap.particles.velocity)
        frame.particles.image = np.zeros((snap.particles.N, 3), dtype=np.int32)
        tmp = out + ".tmp"
        with gsd.hoomd.open(name=tmp, mode="w") as fh:
            fh.append(frame)
        os.replace(tmp, out)  # atomic, so a racing reader never sees a part file
    return out


def equil_cache_path(n_particles, seed, cache_dir, equil_time=500.0,
                     equil_kT=EQUIL_KT):
    return os.path.join(
        cache_dir,
        f"equil_N{n_particles}_s{seed}_t{equil_time:g}_kT{equil_kT:g}.gsd")


def equilibrated_start(
    n_particles, seed, cache_dir, equil_time=500.0, equil_kT=EQUIL_KT,
    device=None, nlist_buffer=0.1,
):
    """Path to a cached kT-independent equilibrium configuration, building it
    if absent.  dt and the pair object are NOT part of the key, on purpose."""
    os.makedirs(cache_dir, exist_ok=True)
    path = equil_cache_path(n_particles, seed, cache_dir, equil_time, equil_kT)
    if not os.path.exists(path):
        equilibrate(n_particles, seed, path, equil_time, equil_kT, EQUIL_DT,
                    EQUIL_PAIR, device, nlist_buffer)
    return path


def run_one(
    kT,
    seed,
    out,
    n_particles=300,
    dt=0.01,
    steps=100000,
    write_dt=10.0,
    equil_time=500.0,
    equil_kT=EQUIL_KT,
    equil_at_target_kT=False,
    pair="dpdmorse",
    device=None,
    nlist_buffer=0.1,
    equil_cache="outputs/equil",
):
    """Prepare an equilibrated start, run the fixed protocol, write `out`.

    equil_at_target_kT=True switches off the kT-rescaling and equilibrates for
    `equil_time` AT the target kT instead -- used only to verify the two agree.
    """
    L = _check_box(n_particles, nlist_buffer)
    period = int(round(write_dt / dt))
    dev = device or hoomd.device.CPU()

    if equil_at_target_kT:
        os.makedirs(equil_cache, exist_ok=True)
        start = os.path.join(
            equil_cache,
            f"equilT_N{n_particles}_s{seed}_t{equil_time:g}_kT{kT:g}.gsd")
        if not os.path.exists(start):
            equilibrate(n_particles, seed, start, equil_time, kT, EQUIL_DT,
                        EQUIL_PAIR, dev, nlist_buffer)
        equil_kT_used = kT
    else:
        start = equilibrated_start(n_particles, seed, equil_cache, equil_time,
                                   equil_kT, dev, nlist_buffer)
        equil_kT_used = equil_kT

    sim = hoomd.Simulation(device=dev, seed=int(seed) + 1)
    sim.create_state_from_gsd(filename=start)

    snap = sim.state.get_snapshot()
    if snap.communicator.rank == 0:
        assert np.allclose(snap.particles.diameter, R_SOLVENT_DIAMETER), (
            "DPDMorse subtracts 0.5 per typeid-0 particle; diameter must be 1.0"
        )

    # the momenta are the ONLY thing that has to change with kT
    sim.state.thermalize_particle_momenta(filter=hoomd.filter.All(), kT=kT)
    zero_net_momentum(sim.state)

    nlist = hoomd.md.nlist.Cell(buffer=nlist_buffer)
    forces = build_forces(kT, pair, nlist)
    sim.operations.integrator = hoomd.md.Integrator(
        dt=dt,
        forces=[forces],
        methods=[hoomd.md.methods.ConstantVolume(
            filter=hoomd.filter.All(), thermostat=None)],
    )

    thermo = hoomd.md.compute.ThermodynamicQuantities(filter=hoomd.filter.All())
    sim.operations.computes.append(thermo)
    logger = hoomd.logging.Logger()
    logger.add(
        thermo,
        quantities=[
            "kinetic_temperature",
            "potential_energy",
            "kinetic_energy",
            "pressure",
            "translational_degrees_of_freedom",
        ],
    )
    logger.add(sim, quantities=["timestep", "tps"])

    step0 = int(sim.timestep)
    gsd_writer = hoomd.write.GSD(
        trigger=hoomd.trigger.Periodic(period, phase=step0 % period),
        filename=out,
        filter=hoomd.filter.All(),
        mode="wb",
        dynamic=["property", "momentum", "attribute"],
        logger=logger,
    )
    sim.operations.writers.append(gsd_writer)

    sim.run(steps, write_at_start=True)
    gsd_writer.flush()

    return dict(
        kT=float(kT),
        seed=int(seed),
        N=int(n_particles),
        rho=RHO,
        L=float(L),
        dt=float(dt),
        steps=int(steps),
        period=int(period),
        write_dt=float(write_dt),
        equil_time=float(equil_time),
        equil_kT=float(equil_kT_used),
        equil_at_target_kT=bool(equil_at_target_kT),
        equil_start=start,
        tau_struct=float(struct_relax_time(kT)),
        tau_struct_equil=float(struct_relax_time(equil_kT_used)),
        equil_relax_times=float(equil_time / struct_relax_time(equil_kT_used)),
        production_step0=step0,
        pair=pair,
        gamma=GAMMA,
        A0=float(A0_OVER_KT * kT / R_C),
        r_cut=R_C,
        nlist_buffer=float(nlist_buffer),
        out=out,
        tps=float(sim.tps),
        n_frames_expected=int(steps // period) + 1,
    )
