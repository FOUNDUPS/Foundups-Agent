(function (global) {
  'use strict';

  var LEGAL_NOTICE = 'Not a law firm. No legal advice. Submission creates no attorney-client relationship. No fee-sharing or referral bounty is offered.';
  var OPSEC_NOTICE = 'Do not submit classified, controlled, privileged, or sensitive personal information.';
  var YOUTUBE_UNLISTED_NOTICE = 'Anyone who receives an unlisted YouTube link can reshare it. Open-case guest viewing requires explicit consent and approval.';
  var RESTRICTED_COUNSEL_SUMMARY = 'Restricted counsel work product (internal strategy, outreach target lists, and private intake credentials) remains withheld inside Legal Team.';

  var CASES = {
    'CUBE-CA-001': {
      cube_id: 'CUBE-CA-001',
      foundup_id: 'classaction_ca_001',
      title: 'SpaceX / Starlink Conflict Communications Research',
      subject: 'SpaceX / Starlink',
      dated_status: 'Researched as of 2026-12-02 (no court filing verified in public search scope)',
      engineering_state: 'IMPLEMENTED_LOCAL',
      evidence_type: 'attributed_allegation',
      visibility_class: 'PUBLIC_APPROVED',
      legal_procedure_status: 'no_filing_verified_in_scope',
      summary: 'Tracks attributed November 28, 2026 Washington Post reporting regarding alleged unauthorized Starlink use during the 2026 conflict, SpaceX public denial on X, Iranian Foreign Ministry response, and Hencely v. Fluor preemption framework research.',
      research_holds: [
        { topic: 'Ukraine terminal service events', status: 'PROPOSED_RESEARCH', reason: 'Held pending verified primary-record dossier.' },
        { topic: 'Launch-site environmental claims', status: 'PROPOSED_RESEARCH', reason: 'Held pending verified regulatory/docket citations.' }
      ],
      party_responses: [
        {
          party: 'SpaceX',
          date: '2026-11-28',
          evidence_type: 'party_response',
          statement: 'Publicly denied the Washington Post report on X as "patently false and grossly inaccurate," stating SpaceX found no evidence internally or from the Pentagon that Iranian forces used Starlink.'
        },
        {
          party: 'Iranian Foreign Ministry',
          date: '2026-11-28 / 2026-11-29',
          evidence_type: 'party_response',
          statement: 'Spokesperson Esmaeil Baqaei stated smuggled Starlink hardware became "lawful spoils" of war while declining to explicitly confirm or deny military use.'
        }
      ],
      source_provenance: {
        source: 'https://www.washingtonpost.com/national-security/2026/11/28/iran-used-elon-musks-starlink-internet-satellite-system-attack-us/',
        publication_date: '2026-11-28',
        observed_at: '2026-12-02T08:52:00+09:00',
        coverage_limits: 'Attributed journalism is not proof of underlying allegations. No civil complaint or class action filing against SpaceX on this subject was verified within public web search scope as of 2026-12-02.'
      },
      doc_ids: ['TILE-DOC-00', 'TILE-DOC-01', 'TILE-DOC-02', 'TILE-DOC-03', 'TILE-DOC-04', 'TILE-DOC-05'],
      synthetic_fixture_id: 'FIXTURE-CA-001-SYNTHETIC'
    },
    'CUBE-CA-002': {
      cube_id: 'CUBE-CA-002',
      foundup_id: 'classaction_ca_002',
      title: 'NVIDIA / Kistenmacher Securities Class Action Research',
      subject: 'NVIDIA Corporation & Jen-Hsun Huang',
      dated_status: 'Complaint filed 2026-11-09 (N.D. Cal. 5:26-cv-13448; lead plaintiff deadline 2027-01-08)',
      engineering_state: 'IMPLEMENTED_LOCAL',
      evidence_type: 'court_record',
      visibility_class: 'PUBLIC_APPROVED',
      legal_procedure_status: 'complaint_filed',
      summary: 'Proposed PSLRA federal securities class action filed November 9, 2026 in U.S. District Court N.D. Cal. before Hon. Charles R. Breyer regarding Megaspeed / export-control and disclosure allegations. Filing a proposed complaint establishes neither class certification, liability, nor court-appointed lead counsel.',
      research_holds: [],
      party_responses: [
        {
          party: 'NVIDIA Board / CEO (attributed public reaction)',
          date: '2026-11',
          evidence_type: 'attributed_allegation',
          statement: 'Public reporting noted NVIDIA board initiation of an independent investigation and acknowledgment of an executive relationship; formal merits answer/motion posture remains pending initial case schedule (CMC 2027-02-12).'
        }
      ],
      source_provenance: {
        source: 'https://www.govinfo.gov/app/details/USCOURTS-cand-3_26-cv-13448',
        docket: 'N.D. Cal. 5:26-cv-13448 (reconciled from initial 3:26-cv-13448 assignment; misprinted as 5:26-cv-13488 in some press notices)',
        filing_date: '2026-11-09',
        observed_at: '2026-12-02T08:52:00+09:00',
        coverage_limits: 'Early PSLRA pleading stage only; no certification order, liability finding, or lead-counsel appointment exists.'
      },
      doc_ids: ['TILE-DOC-00', 'TILE-DOC-02', 'TILE-DOC-03', 'TILE-DOC-04', 'TILE-DOC-05'],
      synthetic_fixture_id: 'FIXTURE-CA-002-SYNTHETIC'
    }
  };

  var DOCUMENTS = {
    'TILE-DOC-00': {
      doc_id: 'TILE-DOC-00',
      title: 'TILE-DOC-00: Start Here & Research Roadmap',
      visibility_class: 'PUBLIC_APPROVED',
      open_access_tier: 'PUBLIC_OPEN',
      engineering_state: 'IMPLEMENTED_LOCAL',
      evidence_type: 'legal_analysis',
      legal_procedure_status: 'researched',
      edition_revision: 'sha256:6112b794731da7269473b79ebe58e08180e75d6391c71afa2bfb7d0507d21c36',
      applicable_case_ids: ['CUBE-CA-001', 'CUBE-CA-002', 'CUBE-CA-003', 'CUBE-CA-004'],
      primary_case_id: null,
      source: 'modules/foundups/classaction/ROADMAP.md',
      date: '2026-12-02',
      observed_at: '2026-12-02T08:52:00+09:00',
      uncertainty: 'Public orientation edition as of 2026-12-02. Does not constitute legal advice or form an attorney-client relationship.',
      sections: [
        {
          section_anchor: 'sec-0-orientation',
          heading: '1. Public Open Research Charter',
          body: 'ClassAction organizes public-approved primary records, court dockets, procedural rules, and ethical guardrails under distinct case cubes so topics and defendants never blur together.'
        },
        {
          section_anchor: 'sec-0-workflow',
          heading: '2. Document <-> Video Reaction Workflow',
          body: 'Any visitor may read all six public research editions openly. Admitted members can switch into the scoped Video view for a passage, publish a reviewed 60-second unlisted AutoPost reaction after explicit unlisted reshare consent, and return to this exact anchor.'
        },
        {
          section_anchor: 'sec-0-holds',
          heading: '3. Active Research Holds (PROPOSED_RESEARCH)',
          body: 'Ukraine battlefield connectivity and Launch-site environmental incidents remain tagged PROPOSED_RESEARCH without claim verification until primary records are audited.'
        }
      ],
      excerpt: 'Public orientation for ClassAction inside p.fMALL covering CUBE-CA-001 and CUBE-CA-002, open edition anchors, Video reaction rounds, and active research holds.'
    },
    'TILE-DOC-01': {
      doc_id: 'TILE-DOC-01',
      title: 'TILE-DOC-01: Legal Feasibility & Precedent (Hencely v. Fluor)',
      visibility_class: 'PUBLIC_APPROVED',
      open_access_tier: 'PUBLIC_OPEN',
      engineering_state: 'IMPLEMENTED_LOCAL',
      evidence_type: 'court_record',
      legal_procedure_status: 'no_filing_verified_in_scope',
      edition_revision: 'sha256:e7b78752bcc64de037dc4c302880e4ba780a8f365bfb89573d647de4fc6606d1',
      applicable_case_ids: ['CUBE-CA-001', 'CUBE-CA-003', 'CUBE-CA-004'],
      primary_case_id: 'CUBE-CA-001',
      source: 'https://www.supremecourt.gov/opinions/25pdf/24-924_3d9g.pdf',
      date: '2026-04-22',
      observed_at: '2026-12-02T08:52:00+09:00',
      uncertainty: 'Hencely holding establishes preemption doctrine only; it establishes neither facts nor liability for SpaceX/Starlink. Not applicable to CUBE-CA-002.',
      sections: [
        {
          section_anchor: 'sec-1-hencely-rule',
          heading: '1. Hencely v. Fluor Holding (2026-04-22)',
          body: 'The Supreme Court held 6-3 (Thomas, J.) that combatant-activities preemption under the FTCA does not bar state tort claims against contractors when federal authorities neither ordered nor authorized the challenged conduct.'
        },
        {
          section_anchor: 'sec-1-ca001-fit',
          heading: '2. Bounded Applicability to CUBE-CA-001 Only',
          body: 'Feasibility depends on establishing unapproved commercial-network conduct, proximate causation, and cognizable injuries in a proper forum. Reported allegations are denied by SpaceX on X and unconfirmed as a filed lawsuit as of 2026-12-02.'
        }
      ],
      case_excerpts: {
        'CUBE-CA-001': 'In Hencely v. Fluor Corp., No. 24-924 (decided Apr. 22, 2026, 6-3, Thomas, J.), state-law tort claims against contractors in war zones are not preempted where the federal government neither ordered nor authorized the challenged conduct. Strictly scoped to CUBE-CA-001 research.'
      }
    },
    'TILE-DOC-02': {
      doc_id: 'TILE-DOC-02',
      title: 'TILE-DOC-02: Rule 23, PSLRA & MDL Procedural Primer',
      visibility_class: 'PUBLIC_APPROVED',
      open_access_tier: 'PUBLIC_OPEN',
      engineering_state: 'IMPLEMENTED_LOCAL',
      evidence_type: 'legal_analysis',
      legal_procedure_status: 'complaint_filed',
      edition_revision: 'sha256:27f75954a24f4b89d6d7b1d8042a7cbe434e583ffd45ab43a3bb1b4ee8fffe57',
      applicable_case_ids: ['CUBE-CA-001', 'CUBE-CA-002', 'CUBE-CA-003', 'CUBE-CA-004'],
      primary_case_id: 'CUBE-CA-002',
      source: 'Federal Rules of Civil Procedure Rule 23; 15 U.S.C. 78u-4 (PSLRA)',
      date: '2026-12-02',
      observed_at: '2026-12-02T08:52:00+09:00',
      uncertainty: 'Educational procedural summary only; not legal advice. Filing in CUBE-CA-002 establishes neither class certification, liability, nor lead-counsel appointment.',
      sections: [
        {
          section_anchor: 'sec-2-rule23',
          heading: '1. FRCP Rule 23 Prerequisites',
          body: 'Any putative class must satisfy Rule 23(a) numerosity, commonality, typicality, and adequacy, plus at least one Rule 23(b) pathway before certification.'
        },
        {
          section_anchor: 'sec-2-pslra-docket',
          heading: '2. PSLRA Framework in CUBE-CA-002 (N.D. Cal. 5:26-cv-13448)',
          body: 'Kistenmacher v. NVIDIA Corp. (filed 2026-11-09, reassigned to Hon. Charles R. Breyer) sets a statutory PSLRA lead-plaintiff motion deadline of Jan 8, 2027 and initial CMC on Feb 12, 2027.'
        }
      ],
      case_excerpts: {
        'CUBE-CA-001': 'Educational Rule 23 overview (numerosity, commonality, typicality, adequacy, predominance/superiority) for CUBE-CA-001 research. No Rule 23 complaint or certification motion is verified filed for SpaceX/Starlink in this scope.',
        'CUBE-CA-002': 'In CUBE-CA-002 (Kistenmacher v. NVIDIA Corp., N.D. Cal. 5:26-cv-13448, filed Nov. 9, 2026), PSLRA requires notice and a 60-day lead-plaintiff window (deadline Jan. 8, 2027) before class certification briefing. No class has been certified.'
      }
    },
    'TILE-DOC-03': {
      doc_id: 'TILE-DOC-03',
      title: 'TILE-DOC-03: Public Participation & ABA Ethics Safeguards',
      visibility_class: 'PUBLIC_APPROVED',
      open_access_tier: 'PUBLIC_OPEN',
      engineering_state: 'IMPLEMENTED_LOCAL',
      evidence_type: 'legal_analysis',
      legal_procedure_status: 'researched',
      edition_revision: 'sha256:84baadf43728cb08e522f6178d6d14bfbf03e39225de0445049bc520f1881027',
      applicable_case_ids: ['CUBE-CA-001', 'CUBE-CA-002', 'CUBE-CA-003', 'CUBE-CA-004'],
      primary_case_id: null,
      source: 'ABA Model Rules of Professional Conduct 5.4, 5.5, 7.3',
      date: '2026-12-02',
      observed_at: '2026-12-02T08:52:00+09:00',
      uncertainty: 'FoundUps and ClassAction are not law firms and do not represent claimants or select lead counsel. Internal counsel agreements remain withheld in Legal Team.',
      sections: [
        {
          section_anchor: 'sec-3-non-law-firm',
          heading: '1. Non-Law-Firm & No Fee-Splitting Boundary (ABA 5.4 / 5.5)',
          body: 'Platform compute credits and documentation tools support public research only. They confer zero contingency-fee interest and never substitute for licensed legal representation.'
        },
        {
          section_anchor: 'sec-3-solicitation-wall',
          heading: '2. No Solicitation & Endorsement Non-Binding Notice (ABA 7.3)',
          body: 'Coalition preferences and attorney interest registrations are informational and non-binding. Only court orders or direct engagement with vetted counsel establish representation.'
        }
      ],
      excerpt: 'Open public edition explaining ABA Model Rules 5.4, 5.5, and 7.3 boundaries separating research participation from Legal Team counsel work product.'
    },
    'TILE-DOC-04': {
      doc_id: 'TILE-DOC-04',
      title: 'TILE-DOC-04: Venue, Parties & Public Response Matrix',
      visibility_class: 'PUBLIC_APPROVED',
      open_access_tier: 'PUBLIC_OPEN',
      engineering_state: 'IMPLEMENTED_LOCAL',
      evidence_type: 'party_response',
      legal_procedure_status: 'researched',
      edition_revision: 'sha256:d17d303a3ca7e4b3942387adcf7f2b1630c4051acd61708a92f969e86dd87f72',
      applicable_case_ids: ['CUBE-CA-001', 'CUBE-CA-002', 'CUBE-CA-003', 'CUBE-CA-004'],
      primary_case_id: 'CUBE-CA-001',
      source: 'Public docket anchors + party public statements as of 2026-12-02',
      date: '2026-12-02',
      observed_at: '2026-12-02T08:52:00+09:00',
      uncertainty: 'News reporting represents attributed allegations only; SpaceX publicly denied military authorization/use on X. Ukraine and Launch-site remain PROPOSED_RESEARCH.',
      sections: [
        {
          section_anchor: 'sec-4-ca001-parties',
          heading: '1. CUBE-CA-001 Parties & Party Response (SpaceX / Starlink)',
          body: 'Subject: SpaceX / Starlink reporting (2026-11-28). SpaceX issued a public denial on X; Iran Foreign Ministry statements did not confirm military operation. Ukraine and Launch-site sub-topics remain PROPOSED_RESEARCH.'
        },
        {
          section_anchor: 'sec-4-ca002-venue',
          heading: '2. CUBE-CA-002 Venue & Docket (NVIDIA / N.D. Cal.)',
          body: 'Forum: U.S. District Court, Northern District of California, Case No. 5:26-cv-13448 (Kistenmacher v. NVIDIA Corp., filed 2026-11-09). Tracked separately from CUBE-CA-001.'
        }
      ],
      case_excerpts: {
        'CUBE-CA-001': 'Public venue and party-response summary for SpaceX / Starlink (Washington Post 2026-11-28 reporting + SpaceX denial on X). Ukraine and Launch-site remain PROPOSED_RESEARCH.',
        'CUBE-CA-002': 'Public venue anchor for Kistenmacher v. NVIDIA Corp. (N.D. Cal. 5:26-cv-13448, Hon. Charles R. Breyer). Internal firm outreach lists remain withheld to Legal Team.'
      }
    },
    'TILE-DOC-05': {
      doc_id: 'TILE-DOC-05',
      title: 'TILE-DOC-05: FME Participation & Privacy Disclosure Spec',
      visibility_class: 'PUBLIC_APPROVED',
      open_access_tier: 'PUBLIC_OPEN',
      engineering_state: 'IMPLEMENTED_LOCAL',
      evidence_type: 'legal_analysis',
      legal_procedure_status: 'researched',
      edition_revision: 'sha256:b2044eb53bc5c74f595ca40e1a35829322c7e7c9a6f69f1f0124d5ed500fac4a',
      applicable_case_ids: ['CUBE-CA-001', 'CUBE-CA-002', 'CUBE-CA-003', 'CUBE-CA-004'],
      primary_case_id: null,
      source: 'https://support.google.com/youtube/answer/157177?hl=en',
      date: '2026-12-02',
      observed_at: '2026-12-02T08:52:00+09:00',
      uncertainty: 'Live claimant intake forms remain disabled in release candidate; external YouTube unlisted videos carry an inherent link-reshare property disclosed explicitly prior to upload and guest viewing.',
      sections: [
        {
          section_anchor: 'sec-5-unlisted-disclosure',
          heading: '1. YouTube Unlisted Link-Reshare Notice',
          body: 'Per YouTube unlisted-video rules, anyone who receives or forwards an unlisted video link can view and reshare that link. Members must accept this disclosure before posting a 60s reaction, and open-case guest viewing requires explicit consent and approval.'
        },
        {
          section_anchor: 'sec-5-quarantine',
          heading: '2. Quarantine & Synthetic Boundary (CA-v1)',
          body: 'Member submissions and case proposals are validated against CA-v1 quotas and stored in isolated quarantine pending Red Dog analysis and reviewer promotion; nothing overwrites verified public editions automatically.'
        }
      ],
      excerpt: 'Public participation, unlisted YouTube reshare disclosure, and CA-v1 quarantine specification. Provisioned form credentials remain restricted to Legal Team.'
    }
  };

  var SKILLS_PUBLIC_SUMMARIES = [
    {
      skill_id: 'classaction-hub-architect',
      status: 'SPECIFIED_AND_CONTRACT_TESTED_LOCAL',
      summary: 'Governs acyclic primary containment under sector.classaction.foundups, lateral A_rel reuse edges, non-orchestrating visual Case Cubes, and separation of engineering, evidence, visibility, and legal procedure.'
    },
    {
      skill_id: 'attorney-vetting-conflict-wall',
      status: 'SPECIFIED_AND_CONTRACT_TESTED_LOCAL',
      summary: 'Requires dated Bar, firm/domain, identity, and docket/conflict checks. Conflict screening outages or no-match results never auto-clear counsel; designated counsel owns admission and revalidation.'
    },
    {
      skill_id: 'case-proposal-validator',
      status: 'SPECIFIED_AND_CONTRACT_TESTED_LOCAL',
      summary: 'Enforces CA-v1 size/rate limits, content SHA-256 deduplication, private quarantine, two independent evidenced assessments, and counsel approval bound to the exact content revision.'
    },
    {
      skill_id: 'crypto-gate-watermark-and-opsec-guard',
      status: 'SPECIFIED_AND_CONTRACT_TESTED_LOCAL',
      summary: 'Separates identity, authorization, SHA-256 content integrity, Ed25519 key checks, non-destructive deterrence watermark metadata, and supplemental OPSEC screening.'
    }
  ];

  var SYNTHETIC_CLAIMANT_FIXTURES = {
    'FIXTURE-CA-001-SYNTHETIC': {
      fixture_id: 'FIXTURE-CA-001-SYNTHETIC',
      case_id: 'CUBE-CA-001',
      claimant_label: 'Synthetic Research Participant A',
      jurisdiction_state: 'California',
      impact_category: 'service_disruption_sample'
    },
    'FIXTURE-CA-002-SYNTHETIC': {
      fixture_id: 'FIXTURE-CA-002-SYNTHETIC',
      case_id: 'CUBE-CA-002',
      claimant_label: 'Synthetic Shareholder Sample B',
      jurisdiction_state: 'California',
      impact_category: 'pslra_window_sample'
    }
  };

  var SYNTHETIC_PROPOSAL_FIXTURES = {
    'FIXTURE-PROP-SYNTHETIC-01': {
      fixture_id: 'FIXTURE-PROP-SYNTHETIC-01',
      title: 'Synthetic Public Docket Proposal',
      case_subject: 'Public Regulatory Filing Research',
      summary: 'Labelled synthetic proposal fixture exercising validation, quarantine, failure, and retry.'
    }
  };

  var FEEDBACK_ISSUE_CODES = [
    { code: 'SYNTHETIC-A11Y-CONTRAST', label: 'Accessibility / Contrast check (Synthetic)' },
    { code: 'SYNTHETIC-MOBILE-REFLOW', label: 'Mobile viewport reflow check (Synthetic)' },
    { code: 'SYNTHETIC-ROUTE-BACK', label: 'Mall Back navigation check (Synthetic)' }
  ];

  global.CLASSACTION_DATA = {
    LEGAL_NOTICE: LEGAL_NOTICE,
    OPSEC_NOTICE: OPSEC_NOTICE,
    YOUTUBE_UNLISTED_NOTICE: YOUTUBE_UNLISTED_NOTICE,
    RESTRICTED_COUNSEL_SUMMARY: RESTRICTED_COUNSEL_SUMMARY,
    CASES: CASES,
    DOCUMENTS: DOCUMENTS,
    SKILLS_PUBLIC_SUMMARIES: SKILLS_PUBLIC_SUMMARIES,
    SYNTHETIC_CLAIMANT_FIXTURES: SYNTHETIC_CLAIMANT_FIXTURES,
    SYNTHETIC_PROPOSAL_FIXTURES: SYNTHETIC_PROPOSAL_FIXTURES,
    FEEDBACK_ISSUE_CODES: FEEDBACK_ISSUE_CODES
  };
})(typeof window !== 'undefined' ? window : globalThis);
