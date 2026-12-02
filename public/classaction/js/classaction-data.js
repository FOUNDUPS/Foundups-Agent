(function (global) {
  'use strict';

  const LEGAL_NOTICE = 'Not a law firm. No legal advice. Submission creates no attorney-client relationship. No fee-sharing or referral bounty is offered.';
  const OPSEC_NOTICE = 'Do not submit classified, controlled, privileged, or sensitive personal information.';

  const CASES = {
    'CUBE-CA-001': {
      cube_id: 'CUBE-CA-001',
      title: 'SpaceX / Starlink Conflict Communications Research',
      subject: 'SpaceX / Starlink',
      dated_status: 'Researched as of 2026-12-02 (no court filing verified in public search scope)',
      engineering_state: 'IMPLEMENTED_LOCAL',
      evidence_type: 'attributed_allegation',
      visibility_class: 'PUBLIC_APPROVED',
      legal_procedure_status: 'no_filing_verified_in_scope',
      summary: 'Tracks attributed November 28, 2026 Washington Post reporting regarding alleged unauthorized Starlink use during the 2026 conflict, SpaceX public denial on X, Iranian Foreign Ministry response, and Hencely v. Fluor preemption framework research.',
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
      doc_ids: ['TILE-DOC-01', 'TILE-DOC-02', 'TILE-DOC-03', 'TILE-DOC-04', 'TILE-DOC-05'],
      synthetic_fixture_id: 'FIXTURE-CA-001-SYNTHETIC'
    },
    'CUBE-CA-002': {
      cube_id: 'CUBE-CA-002',
      title: 'NVIDIA / Kistenmacher Securities Class Action Research',
      subject: 'NVIDIA Corporation & Jen-Hsun Huang',
      dated_status: 'Complaint filed 2026-11-09 (N.D. Cal. 5:26-cv-13448; lead plaintiff deadline 2027-01-08)',
      engineering_state: 'IMPLEMENTED_LOCAL',
      evidence_type: 'court_record',
      visibility_class: 'PUBLIC_APPROVED',
      legal_procedure_status: 'complaint_filed',
      summary: 'Proposed PSLRA federal securities class action filed November 9, 2026 in U.S. District Court N.D. Cal. before Hon. Charles R. Breyer regarding Megaspeed / export-control and disclosure allegations. Filing a proposed complaint establishes neither class certification, liability, nor court-appointed lead counsel.',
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
      doc_ids: ['TILE-DOC-01', 'TILE-DOC-02', 'TILE-DOC-03', 'TILE-DOC-04', 'TILE-DOC-05'],
      synthetic_fixture_id: 'FIXTURE-CA-002-SYNTHETIC'
    }
  };

  const DOCUMENTS = {
    'TILE-DOC-00': {
      doc_id: 'TILE-DOC-00',
      title: 'START HERE: ClassAction Overview & Stage Roadmap',
      visibility_class: 'PUBLIC_APPROVED',
      engineering_state: 'IMPLEMENTED_LOCAL',
      evidence_type: 'legal_analysis',
      legal_procedure_status: 'researched',
      source: 'modules/foundups/classaction/ROADMAP.md',
      date: '2026-12-02',
      observed_at: '2026-12-02T08:52:00+09:00',
      uncertainty: 'Original private Drive source packet is unverified in this session (no signed-in Drive plugin); public copy uses verified public anchors and Stage 1 POC scope only.',
      excerpt: 'ClassAction organizes fragmented public legal research into reusable Case Cubes, accessible public readers, synthetic Stage 1 walkthroughs, quarantined proposals, and gated counsel workspaces. Stage 1 disables live claimant intake and protects restricted counsel work product.'
    },
    'TILE-DOC-01': {
      doc_id: 'TILE-DOC-01',
      title: 'Legal Feasibility & Precedent (Hencely v. Fluor Distinction)',
      visibility_class: 'PUBLIC_APPROVED',
      engineering_state: 'IMPLEMENTED_LOCAL',
      evidence_type: 'court_record',
      legal_procedure_status: 'researched',
      source: 'https://www.supremecourt.gov/opinions/25pdf/24-924_3d9g.pdf',
      date: '2026-04-22',
      observed_at: '2026-12-02T08:52:00+09:00',
      uncertainty: 'Verified via secondary SCOTUS summaries pending direct PDF ingestion. Hencely establishes no liability in SpaceX, NVIDIA, or any other matter.',
      case_excerpts: {
        'CUBE-CA-001': 'In Hencely v. Fluor Corp., No. 24-924 (decided Apr. 22, 2026, 6-3, Thomas, J.), the Supreme Court held that state-law tort claims against military contractors in war zones are not preempted where the federal government neither ordered nor authorized the contractor\'s challenged conduct. Researchers distinguish that preemption holding from any unfiled SpaceX/Starlink tort theory.',
        'CUBE-CA-002': 'For CUBE-CA-002 (Kistenmacher v. NVIDIA Corp., N.D. Cal. 5:26-cv-13448), federal Exchange Act / PSLRA pleading standards govern securities claims; Hencely v. Fluor (contractor preemption) is cited solely as comparative research context and does not establish securities liability.'
      }
    },
    'TILE-DOC-02': {
      doc_id: 'TILE-DOC-02',
      title: 'Rule 23, PSLRA & MDL Procedural Reference',
      visibility_class: 'PUBLIC_APPROVED',
      engineering_state: 'IMPLEMENTED_LOCAL',
      evidence_type: 'legal_analysis',
      legal_procedure_status: 'researched',
      source: 'Federal Rules of Civil Procedure Rule 23; PSLRA 15 U.S.C. 78u-4',
      date: '2026-12-02',
      observed_at: '2026-12-02T08:52:00+09:00',
      uncertainty: 'General educational reference only; does not establish Rule 23 certification in any case.',
      case_excerpts: {
        'CUBE-CA-001': 'Educational Rule 23 overview (numerosity, commonality, typicality, adequacy, predominance/superiority) for CUBE-CA-001 research. No Rule 23 complaint or certification motion is verified filed for SpaceX/Starlink in this scope.',
        'CUBE-CA-002': 'In CUBE-CA-002 (Kistenmacher v. NVIDIA, filed Nov. 9, 2026), PSLRA requires notice and a 60-day lead-plaintiff window (deadline Jan. 8, 2027) before class certification briefing. No class has been certified and no lead counsel has been appointed.'
      }
    },
    'TILE-DOC-03': {
      doc_id: 'TILE-DOC-03',
      title: 'Intake & Ethics Blueprint (ABA Rules 5.4 / 5.5 / 7.3)',
      visibility_class: 'RESTRICTED_COUNSEL',
      engineering_state: 'IMPLEMENTED_LOCAL',
      evidence_type: 'legal_analysis',
      legal_procedure_status: 'researched',
      source: 'https://www.americanbar.org/groups/professional_responsibility/publications/model_rules_of_professional_conduct/rule_5_4_professional_independence_of_a_lawyer/',
      date: '2026-12-02',
      observed_at: '2026-12-02T08:52:00+09:00',
      uncertainty: 'Full counsel ethics blueprint is RESTRICTED_COUNSEL and omitted from static public bundles. Public notices do not certify compliance; counsel review of ABA Rules 5.4, 5.5, and 7.3 is required before live operation.',
      preview_only: true,
      synthetic_sample: 'LABELLED SYNTHETIC PREVIEW: Stage 1 displays non-law-firm notices, bars fee-sharing/referral bounties, disables attachments, and blocks live claimant transmission pending designated counsel sign-off.'
    },
    'TILE-DOC-04': {
      doc_id: 'TILE-DOC-04',
      title: 'Venue, Parties & Counsel Outreach Matrix',
      visibility_class: 'RESTRICTED_COUNSEL',
      engineering_state: 'IMPLEMENTED_LOCAL',
      evidence_type: 'attributed_allegation',
      legal_procedure_status: 'researched',
      source: 'Public docket anchors + gated counsel workspace contract',
      date: '2026-12-02',
      observed_at: '2026-12-02T08:52:00+09:00',
      uncertainty: 'Counsel outreach lists and strategy remain RESTRICTED_COUNSEL and are absent from this static bundle.',
      preview_only: true,
      synthetic_sample: 'LABELLED SYNTHETIC PREVIEW: Venue anchors track N.D. Cal. (CUBE-CA-002) and preserve case-isolated counsel access boundaries.'
    },
    'TILE-DOC-05': {
      doc_id: 'TILE-DOC-05',
      title: 'FME & Intake Adapter Specification',
      visibility_class: 'RESTRICTED_COUNSEL',
      engineering_state: 'IMPLEMENTED_LOCAL',
      evidence_type: 'legal_analysis',
      legal_procedure_status: 'researched',
      source: 'modules/foundups/classaction/src/intake_adapters.py',
      date: '2026-12-02',
      observed_at: '2026-12-02T08:52:00+09:00',
      uncertainty: 'Live Google Forms URLs and field entry IDs are unverified and disabled in Stage 1.',
      preview_only: true,
      synthetic_sample: 'LABELLED SYNTHETIC PREVIEW: Defines distinct v1 adapters for claimant, attorney, proposal, and feedback flows without exposing private endpoints or credentials.'
    }
  };

  const SKILLS_PUBLIC_SUMMARIES = [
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

  const SYNTHETIC_CLAIMANT_FIXTURES = {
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

  const SYNTHETIC_PROPOSAL_FIXTURES = {
    'FIXTURE-PROP-SYNTHETIC-01': {
      fixture_id: 'FIXTURE-PROP-SYNTHETIC-01',
      title: 'Synthetic Public Docket Proposal',
      case_subject: 'Public Regulatory Filing Research',
      summary: 'Labelled synthetic proposal fixture exercising validation, quarantine, failure, and retry.'
    }
  };

  const FEEDBACK_ISSUE_CODES = [
    { code: 'SYNTHETIC-A11Y-CONTRAST', label: 'Accessibility / Contrast check (Synthetic)' },
    { code: 'SYNTHETIC-MOBILE-REFLOW', label: 'Mobile viewport reflow check (Synthetic)' },
    { code: 'SYNTHETIC-ROUTE-BACK', label: 'Mall Back navigation check (Synthetic)' }
  ];

  global.CLASSACTION_DATA = {
    LEGAL_NOTICE: LEGAL_NOTICE,
    OPSEC_NOTICE: OPSEC_NOTICE,
    CASES: CASES,
    DOCUMENTS: DOCUMENTS,
    SKILLS_PUBLIC_SUMMARIES: SKILLS_PUBLIC_SUMMARIES,
    SYNTHETIC_CLAIMANT_FIXTURES: SYNTHETIC_CLAIMANT_FIXTURES,
    SYNTHETIC_PROPOSAL_FIXTURES: SYNTHETIC_PROPOSAL_FIXTURES,
    FEEDBACK_ISSUE_CODES: FEEDBACK_ISSUE_CODES
  };
})(typeof window !== 'undefined' ? window : globalThis);

