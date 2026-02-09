# Pythia Event History Output to HepMC

## Overview

This feature enables outputting the **complete Pythia event record** to HepMC format, capturing the full particle history including all intermediate states, mother-daughter relationships, and production vertices.

## What Gets Captured

### Full Event Record
- **All particles** from the Pythia event (typically 100-1000+ particles per event)
- Complete particle history with status codes
- Mother-daughter relationships
- Production vertices and times
- Color flow information
- All intermediate states (ISR, FSR, MPI, beam remnants, etc.)

### JETSCAPE Selection Marking
Particles that pass JETSCAPE's selection criteria (the ones that will undergo medium evolution) are marked with a special HepMC attribute: `jetscape_selected=1`

This allows you to:
- See which particles JETSCAPE selected from the full history
- Trace back the ancestry of selected partons
- Understand the filtering process
- Correlate full Pythia output with JETSCAPE simulation

## Implementation Details

### Location in Code
**File:** `JETSCAPE/src/initialstate/PythiaGun.cc`  
**Insertion Point:** After line 277 (Option 2 - after event validation)

The full event is captured **after** JETSCAPE's filtering validates the event, ensuring only events that actually get processed are written to HepMC.

### What JETSCAPE Filters

Events must pass these criteria before the full history is written:

1. **Particle Status:** Only status 62 partons (outgoing from MPI/ISR/FSR)
2. **Particle Type:** Quarks (u,d,s,c,b), gluons (g), photons (γ)
3. **Momentum Cutoff:** pT or |p| > `softMomentumCutoff`
4. **Minimum Particles:** At least 2 particles must pass filters
5. **pTHat Range:** Within specified pTHatMin/pTHatMax

## How to Enable

### XML Configuration

Add this parameter to your XML configuration file under the `<PythiaGun>` section:

```xml
<Hard>
  <PythiaGun>
    <name>PythiaGun</name>
    <pTHatMin>1</pTHatMin>
    <pTHatMax>100</pTHatMax>
    <eCM>5020</eCM>
    <FSR_on>1</FSR_on>
    <softMomentumCutoff>1.0</softMomentumCutoff>
    
    <!-- Enable full Pythia history output -->
    <write_pythia_history>1</write_pythia_history>
    
    <LinesToRead>
      <!-- Your Pythia settings -->
    </LinesToRead>
  </PythiaGun>
</Hard>
```

**Parameters:**
- `write_pythia_history`: Set to `1` to enable, `0` to disable (default: 0)

### Building with HepMC Support

The feature requires JETSCAPE to be built with HepMC3 support:

```bash
cd JETSCAPE/build
cmake .. -DUSE_HEPMC=ON
make
```

## Output Format

### File Naming
```
pythia_history_event_<event_number>.hepmc
```

Example:
- `pythia_history_event_0.hepmc`
- `pythia_history_event_1.hepmc`
- `pythia_history_event_2.hepmc`

### File Structure

Each HepMC file contains:

1. **Event-level information:**
   - Event number
   - Cross section (in pb)
   - Event weight

2. **All particles with:**
   - PDG ID
   - Status code (Pythia status)
   - 4-momentum (px, py, pz, E)
   - Production vertex (x, y, z, t)
   - Mother particles
   - Daughter particles

3. **Special attribute:**
   - `jetscape_selected=1` for particles selected by JETSCAPE

### Example Event Structure

```
Event #0
├── Total particles: 487
├── JETSCAPE selected: 6 particles
│
├── Particle 0: System (total 4-momentum)
├── Particle 1: Beam proton (status=4)
├── Particle 2: Beam proton (status=4)
├── Particle 3: u quark (status=23, mothers=[1,2])
├── ...
├── Particle 45: gluon (status=62) ✓ jetscape_selected=1
├── Particle 46: u quark (status=62) ✓ jetscape_selected=1
├── ...
└── Particle 486: beam remnant (status=83)
```

## Reading the Output

### Using HepMC3 Tools

```bash
# View event in text format
cat pythia_history_event_0.hepmc

# Convert to ROOT format
hepmc3_convert pythia_history_event_0.hepmc pythia_history_event_0.root
```

### Python Analysis Example

```python
import pyhepmc

# Read HepMC file
with pyhepmc.open("pythia_history_event_0.hepmc") as f:
    for event in f:
        print(f"Event {event.event_number}")
        print(f"Total particles: {len(event.particles)}")
        
        # Find JETSCAPE-selected particles
        selected = []
        for p in event.particles:
            if p.attribute("jetscape_selected"):
                selected.append(p)
                print(f"  Selected: PDG={p.pid}, status={p.status}, pT={p.momentum.pt()}")
        
        print(f"JETSCAPE selected: {len(selected)} particles")
```

### C++ Analysis Example

```cpp
#include "HepMC3/ReaderAscii.h"
#include "HepMC3/GenEvent.h"

HepMC3::ReaderAscii reader("pythia_history_event_0.hepmc");
HepMC3::GenEvent event;

while (!reader.failed()) {
    reader.read_event(event);
    
    std::cout << "Event " << event.event_number() << std::endl;
    std::cout << "Total particles: " << event.particles().size() << std::endl;
    
    // Find JETSCAPE-selected particles
    int selected_count = 0;
    for (auto p : event.particles()) {
        if (p->attribute<HepMC3::IntAttribute>("jetscape_selected")) {
            selected_count++;
            std::cout << "  Selected: PDG=" << p->pid() 
                      << ", status=" << p->status()
                      << ", pT=" << p->momentum().pt() << std::endl;
        }
    }
    std::cout << "JETSCAPE selected: " << selected_count << std::endl;
}
```

## File Size Considerations

### Expected File Sizes

For a typical event:
- **Current JETSCAPE output:** ~1-2 KB (5-10 filtered particles)
- **Full Pythia history:** ~20-100 KB (100-1000 particles with full history)
- **Factor:** ~10-50x larger

For 10,000 events:
- **Current:** ~10-20 MB
- **Full history:** ~200 MB - 1 GB

### Recommendations

1. **Start small:** Test with 10-100 events to check file sizes
2. **Selective writing:** Only enable for events of interest
3. **Post-processing:** Filter events later if needed

### Reducing Output Size (Future Options)

If file sizes are too large, you can modify the code to filter:
- Remove status codes > 100 (very detailed intermediate states)
- Keep only ancestry of selected particles
- Remove very soft particles (pT < threshold)
- Skip beam remnants

## Pythia Status Codes

The full event contains particles with various status codes:

| Status | Meaning |
|--------|---------|
| 1 | Final-state particle |
| 2 | Decayed particle |
| 11 | Beam particles |
| 21-29 | Hard process particles |
| 51-59 | Partons in ISR |
| 61-63 | Partons in FSR/MPI |
| 62 | **Outgoing partons from MPI** (JETSCAPE selects these) |
| 83 | Beam remnants |

See [Pythia Event Record Documentation](https://pythia.org/latest-manual/EventRecord.html) for complete list.

## Troubleshooting

### "Cannot write Pythia history - HepMC support not enabled"

**Solution:** Rebuild JETSCAPE with HepMC support:
```bash
cmake .. -DUSE_HEPMC=ON
make
```

### No output files generated

**Possible causes:**
1. `write_pythia_history` not set to 1 in XML
2. No events passing JETSCAPE's selection criteria
3. Permission issues in output directory

**Solution:** Check console output for messages like:
```
[INFO] PythiaGun: Will write full Pythia event history to HepMC
[INFO] Full Pythia event history written to: pythia_history_event_0.hepmc
```

### Files too large

**Solution:** Reduce number of events or implement filtering (see "Reducing Output Size" above)

## Technical Notes

### Vertex Reconstruction

The HepMC output reconstructs the full vertex structure from Pythia:
- Each particle's production vertex is created based on mother particles
- Vertices with the same mother combination are merged
- Beam particles (entries 1-2) are added directly without production vertices

### Coordinate Systems

- **Momentum:** GeV/c
- **Position:** mm
- **Time:** mm/c
- **Cross section:** pb (converted from Pythia's mb)

## Credits

**Implementation:** Based on JETSCAPE framework and HepMC3 library  
**Pythia8 Interface:** Uses direct access to `Pythia8::Event` object  
**Insertion Point:** Option 2 (after event validation)

## References

1. [Pythia 8 Event Record](https://pythia.org/latest-manual/EventRecord.html)
2. [HepMC3 Documentation](https://hepmc.web.cern.ch/hepmc/)
3. [JETSCAPE Framework](https://github.com/JETSCAPE/JETSCAPE)
