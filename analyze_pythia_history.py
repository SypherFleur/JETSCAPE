#!/usr/bin/env python3
"""
Analysis script for Pythia event history HepMC files
Requires: pyhepmc (pip install pyhepmc)

Usage: python analyze_pythia_history.py pythia_history_event_0.hepmc
"""

import sys
import os
from collections import defaultdict

try:
    import pyhepmc
except ImportError:
    print("ERROR: pyhepmc not installed. Install with: pip install pyhepmc")
    sys.exit(1)


def analyze_event(event):
    """Analyze a single HepMC event"""
    
    print(f"\n{'='*80}")
    print(f"Event #{event.event_number}")
    print(f"{'='*80}")
    
    # Basic event info
    total_particles = len(event.particles)
    print(f"\nTotal particles in event: {total_particles}")
    
    # Count by status
    status_counts = defaultdict(int)
    for p in event.particles:
        status_counts[p.status] += 1
    
    print("\nParticles by status code:")
    for status in sorted(status_counts.keys()):
        print(f"  Status {status:3d}: {status_counts[status]:4d} particles")
    
    # Find JETSCAPE-selected particles
    selected = []
    for p in event.particles:
        try:
            if p.attribute("jetscape_selected"):
                selected.append(p)
        except:
            pass
    
    print(f"\n{'='*80}")
    print(f"JETSCAPE Selected: {len(selected)} particles")
    print(f"{'='*80}")
    
    if selected:
        print("\nSelected particles details:")
        print(f"{'Index':>6} {'PDG':>6} {'Status':>7} {'pT (GeV)':>10} {'eta':>8} {'phi':>8}")
        print("-" * 80)
        
        for p in selected:
            pt = p.momentum.pt()
            eta = p.momentum.eta()
            phi = p.momentum.phi()
            print(f"{p.id:6d} {p.pid:6d} {p.status:7d} {pt:10.3f} {eta:8.3f} {phi:8.3f}")
        
        # Find mothers of selected particles
        print("\nMother chains for selected particles:")
        for p in selected:
            print(f"\nParticle {p.id} (PDG={p.pid}, status={p.status}):")
            mothers = []
            if p.production_vertex:
                for m in p.production_vertex.particles_in:
                    mothers.append(f"  ← {m.id} (PDG={m.pid}, status={m.status})")
            if mothers:
                for m in mothers:
                    print(m)
            else:
                print("  (No mothers - beam particle?)")
    
    # Count particle types
    print(f"\n{'='*80}")
    print("Particle species (PDG IDs):")
    print(f"{'='*80}")
    
    pid_counts = defaultdict(int)
    for p in event.particles:
        pid_counts[p.pid] += 1
    
    # Common particles
    common_pids = {
        2212: "proton", -2212: "antiproton",
        2: "u", -2: "ubar", 1: "d", -1: "dbar",
        3: "s", -3: "sbar", 4: "c", -4: "cbar",
        5: "b", -5: "bbar",
        21: "gluon", 22: "photon",
        11: "e-", -11: "e+",
        13: "mu-", -13: "mu+",
        23: "Z0", 24: "W+", -24: "W-",
        25: "H0"
    }
    
    print("\nMost common particles:")
    for pid, count in sorted(pid_counts.items(), key=lambda x: -x[1])[:20]:
        name = common_pids.get(pid, f"PID={pid}")
        print(f"  {name:15s}: {count:4d}")
    
    # Event-level information
    if event.cross_section:
        print(f"\n{'='*80}")
        print("Event-level information:")
        print(f"{'='*80}")
        xs = event.cross_section
        print(f"Cross section: {xs.xsec(0):.3e} ± {xs.xsec_err(0):.3e} pb")
    
    if event.weights():
        print(f"Event weight: {event.weights()[0]:.6f}")
    
    return {
        'total_particles': total_particles,
        'selected_particles': len(selected),
        'status_counts': dict(status_counts),
        'pid_counts': dict(pid_counts)
    }


def analyze_file(filename):
    """Analyze HepMC file"""
    
    if not os.path.exists(filename):
        print(f"ERROR: File not found: {filename}")
        return
    
    print(f"\nAnalyzing: {filename}")
    print(f"File size: {os.path.getsize(filename) / 1024:.1f} KB")
    
    with pyhepmc.open(filename) as f:
        event_stats = []
        for event in f:
            stats = analyze_event(event)
            event_stats.append(stats)
    
    # Summary across all events
    if len(event_stats) > 1:
        print(f"\n{'='*80}")
        print(f"SUMMARY ACROSS {len(event_stats)} EVENTS")
        print(f"{'='*80}")
        
        avg_total = sum(s['total_particles'] for s in event_stats) / len(event_stats)
        avg_selected = sum(s['selected_particles'] for s in event_stats) / len(event_stats)
        
        print(f"Average particles per event: {avg_total:.1f}")
        print(f"Average JETSCAPE selected: {avg_selected:.1f}")
        print(f"Selection ratio: {avg_selected/avg_total*100:.2f}%")


def main():
    """Main function"""
    
    if len(sys.argv) < 2:
        print("Usage: python analyze_pythia_history.py <hepmc_file>")
        print("\nExample:")
        print("  python analyze_pythia_history.py pythia_history_event_0.hepmc")
        print("\nAnalyze multiple files:")
        print("  python analyze_pythia_history.py pythia_history_event_*.hepmc")
        sys.exit(1)
    
    for filename in sys.argv[1:]:
        try:
            analyze_file(filename)
        except Exception as e:
            print(f"\nERROR analyzing {filename}: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    main()
