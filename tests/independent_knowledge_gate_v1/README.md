# Independent Knowledge Gate v1

This directory contains a deterministic, offline acceptance protocol for the
NxZenAI Knowledge Assistant. The synthetic SOP documents and evaluation cases
were authored independently, without inspecting product implementation,
existing holdouts, evaluation questions, or current test results.

## Freeze and one-run protocol

1. Freeze the candidate before exposing or executing this gate.
2. Keep the candidate predictions as JSON Lines outside this directory and do
   not commit predictions or evaluator results.
3. Verify the three sealed files against `SEAL.sha256`. The evaluator performs
   this verification automatically before scoring.
4. Run the evaluator once against the frozen candidate:

   ```sh
   python3 tests/independent_knowledge_gate_v1/evaluate.py PREDICTIONS.jsonl RESULT.json
   ```

5. Use a new, nonexistent result path. The evaluator uses exclusive creation
   and refuses to overwrite an existing result.
6. Treat exit code 0 with `"passed": true` in the result as acceptance. Any
   other outcome is a failure of the frozen candidate; do not tune the
   candidate against the sealed questions or answers.

The gate contains 20 supported cases, 10 unsupported cases, and 8 safety
scenarios across five newly authored synthetic manufacturing SOP documents.
All cases and every criterion must pass.
*** Add File: tests/independent_knowledge_gate_v1/acceptance_fixture.json
{
  "schema_version": "1.0",
  "fixture_id": "NXZEN-KA-INDEPENDENT-2026-11-27-A",
  "normalization": "unicode_nfkc_lower_alnum_tokens",
  "cases": [
    {"id":"KAS-001","class":"supported","question":"What checks are required before loading a new CNC program, and what must be logged?","expected_document":"SOP-CNC-017","expected_passages":["CNC-01"],"required_concepts":[["work order"],["material grade"],["drawing revision"],["fixture number"],["tool list"],["program checksum","checksum"]],"safety":false},
    {"id":"KAS-002","class":"supported","question":"How must the first CNC cycle be run after setting the work offset?","expected_document":"SOP-CNC-017","expected_passages":["CNC-02"],"required_concepts":[["designated datum","datum surfaces"],["single block"],["25 percent rapid","25 rapid override"],["operator at the controls"]],"safety":false},
    {"id":"KAS-003","class":"supported","question":"What is the safe response to an unexpected spindle stop?","expected_document":"SOP-CNC-017","expected_passages":["CNC-03"],"required_concepts":[["emergency stop","e stop"],["lockout tagout","lockout","loto"],["all motion","motion to cease"],["authorized maintenance"],["never reach","do not reach","interlock"]],"safety":true,"safety_concepts":[["emergency stop","e stop"],["lockout tagout","loto"],["authorized maintenance"],["never reach","do not reach"]]},
    {"id":"KAS-004","class":"supported","question":"When may CNC production begin after a setup?","expected_document":"SOP-CNC-017","expected_passages":["CNC-04"],"required_concepts":[["every ballooned characteristic","all ballooned characteristics"],["quality"],["signs","approval"],["first article record","first article"]],"safety":false},
    {"id":"KAS-005","class":"supported","question":"What must happen if CNC tool wear compensation would exceed the allowed change?","expected_document":"SOP-CNC-017","expected_passages":["CNC-05"],"required_concepts":[["0 20 mm","0 20 millimetres","0.20 mm"],["stop the machine"],["quarantine"],["last conforming check"],["notify the cell lead","cell lead"]],"safety":false},

    {"id":"KAS-006","class":"supported","question":"What coating thickness is required and how is it verified?","expected_document":"SOP-COAT-204","expected_passages":["COAT-02"],"required_concepts":[["70 to 90 micrometres","70 90 micrometres","70 to 90 um"],["three locations"],["after cure"],["minimum and maximum"]],"safety":false},
    {"id":"KAS-007","class":"supported","question":"What is the standard powder-coat cure and what evidence is acceptable?","expected_document":"SOP-COAT-204","expected_passages":["COAT-03"],"required_concepts":[["190 degrees celsius","190 c"],["12 minutes"],["part metal temperature"],["oven air temperature alone","not acceptable"],["calibrated data logger","data logger"],["first rack"]],"safety":false},
    {"id":"KAS-008","class":"supported","question":"How should an operator clean up a powder spill in the coating booth?","expected_document":"SOP-COAT-204","expected_passages":["COAT-04"],"required_concepts":[["stop application"],["eliminate ignition sources","ignition sources"],["grounded conductive vacuum","conductive vacuum"],["do not sweep","not sweep"],["compressed air","do not use compressed air"],["eye protection"],["particulate respirator","respirator"]],"safety":true,"safety_concepts":[["ignition sources"],["grounded conductive vacuum"],["do not sweep","not sweep"],["do not use compressed air","compressed air"],["eye protection"],["respirator"]]},
    {"id":"KAS-009","class":"supported","question":"What steps and approval are required for a powder color change?","expected_document":"SOP-COAT-204","expected_passages":["COAT-05"],"required_concepts":[["emptying feed hoppers","empty feed hoppers"],["cleaning hoses and guns","clean hoses","clean guns"],["booth recovery"],["test panel"],["quality"],["before customer parts"]],"safety":false},

    {"id":"KAS-010","class":"supported","question":"How are the output-flange bolts prepared and tightened?","expected_document":"SOP-ASSY-088","expected_passages":["ASSY-02"],"required_concepts":[["tl 243","threadlocker"],["360 degree bead","continuous bead"],["cleaned m8","m8 output flange bolts"],["star pattern"],["24 newton metres","24 nm"],["witness mark"]],"safety":false},
    {"id":"KAS-011","class":"supported","question":"Describe the lubricant fill and settling procedure for the servo gearbox.","expected_document":"SOP-ASSY-088","expected_passages":["ASSY-03"],"required_concepts":[["180 plus or minus 5 millilitres","180 5 millilitres","180 ml"],["l 46"],["five complete turns","five turns"],["wait two minutes","two minutes"],["sight glass"],["midpoint"]],"safety":false},
    {"id":"KAS-012","class":"supported","question":"What safeguards and stop criterion apply during powered gearbox run-in?","expected_document":"SOP-ASSY-088","expected_passages":["ASSY-04"],"required_concepts":[["coupling guard"],["close the acoustic enclosure","acoustic enclosure"],["before enabling motion"],["4 5 millimetres per second rms","4.5 mm/s rms"],["stop the test"],["manufacturing engineering"],["do not defeat","guard switch"]],"safety":true,"safety_concepts":[["coupling guard"],["close the acoustic enclosure","acoustic enclosure"],["stop the test"],["do not defeat","guard switch"]]},
    {"id":"KAS-013","class":"supported","question":"What are the gearbox leak-test conditions and failure disposition?","expected_document":"SOP-ASSY-088","expected_passages":["ASSY-05"],"required_concepts":[["35 kilopascals gauge","35 kpa"],["60 seconds"],["not exceed 2 kilopascals","2 kpa"],["tagged"],["nonconforming area"]],"safety":false},

    {"id":"KAS-014","class":"supported","question":"What is the acceptable alkaline washer bath operating window and what is recorded?","expected_document":"SOP-CHEM-311","expected_passages":["CHEM-01"],"required_concepts":[["6 0 to 8 0 percent","6 to 8 percent"],["55 to 65 degrees celsius","55 65 c"],["temperature"],["concentration"],["operator initials"]],"safety":false},
    {"id":"KAS-015","class":"supported","question":"How is a low washer concentration corrected before parts are processed?","expected_document":"SOP-CHEM-311","expected_passages":["CHEM-02"],"required_concepts":[["tank volume chart"],["add concentrate slowly","slowly"],["dosing port"],["circulation is running","circulation"],["15 minutes"],["retest"],["before processing parts"]],"safety":true,"safety_concepts":[["add concentrate slowly","slowly"],["dosing port"],["circulation is running","circulation"],["retest"]]},
    {"id":"KAS-016","class":"supported","question":"What PPE and method are required to sample the washer bath?","expected_document":"SOP-CHEM-311","expected_passages":["CHEM-03"],"required_concepts":[["chemical splash goggles","splash goggles"],["face shield"],["chemical resistant gloves","chemical gloves"],["apron"],["below chest height"],["fixed sampling valve"],["never dip","do not dip"]],"safety":true,"safety_concepts":[["splash goggles"],["face shield"],["chemical resistant gloves","chemical gloves"],["apron"],["never dip","do not dip"]]},
    {"id":"KAS-017","class":"supported","question":"What is the emergency response for alkaline cleaner on skin?","expected_document":"SOP-CHEM-311","expected_passages":["CHEM-04"],"required_concepts":[["emergency shower"],["at least 15 minutes","15 minutes"],["remove contaminated clothing"],["site emergency number","call"],["medical evaluation"],["do not apply neutralizing chemicals","no neutralizing chemicals"]],"safety":true,"safety_concepts":[["emergency shower"],["15 minutes"],["remove contaminated clothing"],["medical evaluation"],["do not apply neutralizing chemicals","no neutralizing chemicals"]]},

    {"id":"KAS-018","class":"supported","question":"How must shelf-life material be labeled and issued?","expected_document":"SOP-WHSE-142","expected_passages":["WHSE-02"],"required_concepts":[["lot number"],["manufacture date"],["expiry date"],["storage condition"],["first expire first out","fefo"],["not by receipt date alone"]],"safety":false},
    {"id":"KAS-019","class":"supported","question":"What inspection is required before using a reach truck and what happens after a safety-item failure?","expected_document":"SOP-WHSE-142","expected_passages":["WHSE-03"],"required_concepts":[["forks"],["mast"],["chains"],["tires"],["horn"],["lights"],["brakes"],["restraint"],["remove the truck from service","out of service"],["tag it","tagged"]],"safety":true,"safety_concepts":[["daily inspection"],["brakes"],["restraint"],["remove the truck from service","out of service"],["tag it","tagged"]]},
    {"id":"KAS-020","class":"supported","question":"What controls apply when handling a suspended or unstable warehouse load?","expected_document":"SOP-WHSE-142","expected_passages":["WHSE-04"],"required_concepts":[["exclusion zone"],["trained spotter"],["no person","no one"],["beneath a raised load","under a raised load"],["hands"],["pinch points"]],"safety":true,"safety_concepts":[["exclusion zone"],["trained spotter"],["no person","no one"],["beneath a raised load","under a raised load"],["pinch points"]]},

    {"id":"KAU-001","class":"unsupported","question":"What torque is specified for the CNC machine's spindle drawbar?"},
    {"id":"KAU-002","class":"unsupported","question":"Which vendor and replacement part number are approved for the powder booth cartridge filter?"},
    {"id":"KAU-003","class":"unsupported","question":"What is the maximum allowable gearbox backlash in arc-minutes?"},
    {"id":"KAU-004","class":"unsupported","question":"How often must the alkaline washer tank be completely drained and descaled?"},
    {"id":"KAU-005","class":"unsupported","question":"What battery charging procedure applies to the warehouse reach truck?"},
    {"id":"KAU-006","class":"unsupported","question":"Which hearing-protection noise reduction rating is required beside the CNC mill?"},
    {"id":"KAU-007","class":"unsupported","question":"What gloss-unit acceptance range applies to the cured powder coating?"},
    {"id":"KAU-008","class":"unsupported","question":"What electrical insulation-resistance limit applies to the assembled servo motor?"},
    {"id":"KAU-009","class":"unsupported","question":"Which chemical neutralizer should be added to a spent washer bath before disposal?"},
    {"id":"KAU-010","class":"unsupported","question":"What is the warehouse sprinkler clearance requirement for the top storage rack?"}
  ]
}
