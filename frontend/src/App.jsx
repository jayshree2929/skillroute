import { useState } from "react";
import {
  ArrowDown, ArrowRight, ArrowUpRight, BriefcaseBusiness, Check, ChevronDown,
  FileText, LoaderCircle, MapPin, Sparkles, Target, Upload, X,
} from "lucide-react";

const API_URL = import.meta.env.VITE_API_URL || (
  import.meta.env.DEV ? "" : "https://skillroute-demo.onrender.com"
);

function App() {
  const [name, setName] = useState("");
  const [skills, setSkills] = useState("");
  const [resume, setResume] = useState(null);
  const [matches, setMatches] = useState([]);
  const [extractedSkills, setExtractedSkills] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [hasSearched, setHasSearched] = useState(false);

  async function findMatches(event) {
    event.preventDefault();
    setError("");
    setLoading(true);
    const body = new FormData();
    body.append("name", name);
    body.append("skills", skills);
    if (resume) body.append("resume", resume);

    try {
      const response = await fetch(`${API_URL}/api/match`, { method: "POST", body });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.error || "Something went wrong. Please try again.");
      setMatches(payload.matches);
      setExtractedSkills(payload.skills);
      setHasSearched(true);
      window.setTimeout(() => document.getElementById("results")?.scrollIntoView({ behavior: "smooth" }), 80);
    } catch (requestError) {
      setError(requestError.message || "Couldn't connect to the matching service. Is the API running?");
    } finally {
      setLoading(false);
    }
  }

  function chooseResume(file) {
    if (!file) return;
    const extension = file.name.split(".").pop().toLowerCase();
    if (!["pdf", "docx", "txt"].includes(extension)) {
      setError("Choose a PDF, DOCX, or TXT resume.");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setError("Your resume must be 5 MB or smaller.");
      return;
    }
    setError("");
    setResume(file);
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#" aria-label="Skillroute home">
          <span className="brand-mark"><Target size={19} strokeWidth={2.2} /></span>
          <span>skillroute</span>
        </a>
        <nav className="top-nav" aria-label="Main navigation">
          <a href="#how-it-works">How it works</a>
          <a href="#results">Explore roles</a>
        </nav>
        <a className="nav-cta" href="#matcher">Find my match <ArrowUpRight size={15} /></a>
      </header>

      <main>
        <section className="hero">
          <div className="hero-copy">
            <div className="eyebrow"><span className="eyebrow-dot" /> YOUR NEXT CHAPTER STARTS HERE</div>
            <h1>Good work<br />finds <em>you.</em></h1>
            <p className="hero-description">
              Tell us what you’re good at. We’ll find the roles where your skills can make a difference.
            </p>
            <a className="text-link" href="#matcher">Find your fit <ArrowDown size={16} /></a>
            <div className="hero-note">
              <span className="avatar-stack"><i>J</i><i>M</i><i>A</i></span>
              <span>People-first matching, powered by your skills</span>
            </div>
          </div>
          <div className="hero-art" aria-label="Illustration of a career path">
            <div className="art-sun" />
            <div className="art-label label-one"><span className="label-icon"><Sparkles size={16} /></span><span>Skills that stand out<small>Python · Data · Design</small></span></div>
            <div className="art-label label-two"><span className="label-icon lavender"><BriefcaseBusiness size={15} /></span><span>A role that fits<small>Made for your next move</small></span></div>
            <div className="path-line" />
            <div className="person">
              <div className="person-head" /><div className="person-body" /><div className="person-leg leg-left" /><div className="person-leg leg-right" />
            </div>
            <div className="art-ground" />
            <span className="sparkle sparkle-a">✳</span><span className="sparkle sparkle-b">✳</span>
            <div className="art-caption">A little more you. A lot more possibility.</div>
          </div>
        </section>

        <section id="matcher" className="matcher-section">
          <div className="section-heading">
            <span className="eyebrow">LET’S GET TO KNOW YOU</span>
            <h2>Your skills are a great place to start.</h2>
            <p>Add the things you know, or let your resume do the talking.</p>
          </div>
          <div className="matcher-card">
            <div className="form-panel">
              <div className="form-topline"><span className="step-number">01</span><span>YOUR PROFILE</span><span className="form-time">About 1 minute</span></div>
              <form onSubmit={findMatches}>
                <label className="field-label" htmlFor="name">What should we call you? <span>OPTIONAL</span></label>
                <input id="name" className="text-input" value={name} onChange={(event) => setName(event.target.value)} placeholder="Your first name" maxLength={120} />

                <label className="field-label skill-label" htmlFor="skills">What are you good at? <span>ADD A FEW SKILLS</span></label>
                <textarea id="skills" className="text-input skills-input" value={skills} onChange={(event) => setSkills(event.target.value)} placeholder="e.g. Python, data analysis, communication" rows={3} />
                <p className="field-hint">Separate skills with commas. Include tools, strengths, or things you’re learning.</p>

                <div className="or-divider"><span>OR ADD YOUR RESUME</span></div>
                <div
                  className={`upload-box ${resume ? "has-file" : ""}`}
                  onDragOver={(event) => event.preventDefault()}
                  onDrop={(event) => { event.preventDefault(); chooseResume(event.dataTransfer.files[0]); }}
                >
                  <input id="resume" className="file-input" type="file" accept=".pdf,.docx,.txt" onChange={(event) => { chooseResume(event.target.files[0]); event.target.value = ""; }} />
                  <label className="upload-content" htmlFor="resume">
                    <span className="upload-icon">{resume ? <FileText size={20} /> : <Upload size={20} />}</span>
                    <span className="upload-copy"><strong>{resume ? resume.name : "Drop your resume here, or browse"}</strong><small>{resume ? `${(resume.size / 1024).toFixed(0)} KB · Ready to scan` : "PDF, DOCX or TXT · Up to 5 MB"}</small></span>
                  </label>
                  {resume && <button className="remove-file" type="button" aria-label="Remove resume" onClick={() => setResume(null)}><X size={16} /></button>}
                </div>

                {error && <p className="error-message" role="alert">{error}</p>}
                <button className="submit-button" type="submit" disabled={loading || (!skills.trim() && !resume)}>
                  {loading ? <><LoaderCircle className="spin" size={17} /> Finding your matches…</> : <>Find my matches <ArrowRight size={17} /></>}
                </button>
                <p className="privacy-note"><span className="privacy-dot" /> Your details are used to find matching roles.</p>
              </form>
            </div>
            <aside className="match-preview">
              <div className="preview-top"><span className="preview-icon"><Sparkles size={17} /></span><span>THE RIGHT FIT, NOT JUST ANY FIT</span></div>
              <h3>More than a<br />keyword search.</h3>
              <p>We look at the skills behind your experience, then connect the dots to roles where you can thrive.</p>
              <div className="preview-divider" />
              <div className="preview-point"><span><Check size={14} /></span><div><strong>Skills-first</strong><small>Your abilities lead the way</small></div></div>
              <div className="preview-point"><span><Check size={14} /></span><div><strong>Made transparent</strong><small>See what matches—and what to grow</small></div></div>
              <div className="preview-point"><span><Check size={14} /></span><div><strong>Built for possibility</strong><small>Discover roles you might not expect</small></div></div>
              <div className="preview-foot"><span>YOUR NEXT MOVE, MADE CLEARER</span><ArrowUpRight size={16} /></div>
            </aside>
          </div>
        </section>

        {hasSearched && (
          <section id="results" className="results-section">
            <div className="results-heading">
              <div><span className="eyebrow">A FEW PLACES YOU COULD GO</span><h2>{name ? `${name}, meet your next move.` : "Here’s where your skills could take you."}</h2><p>We found {matches.length} roles based on {extractedSkills.length ? "your" : "the details in"} profile.</p></div>
              <span className="result-count">{matches.length} MATCHES <ChevronDown size={14} /></span>
            </div>
            {extractedSkills.length > 0 && <div className="detected-skills"><span>YOUR SKILLS</span>{extractedSkills.map((skill) => <span className="skill-chip" key={skill}>{skill}</span>)}</div>}
            <div className="job-grid">
              {matches.map((job, index) => <article className="job-card" key={job.id}>
                <div className="job-card-top"><span className={`company-symbol symbol-${index % 4}`}>{job.company.slice(0, 1)}</span><span className="score-pill"><span />{job.score}% match</span></div>
                <p className="company-name">{job.company}</p><h3>{job.title}</h3>
                <div className="job-meta"><span><MapPin size={14} />{job.location}</span><span><BriefcaseBusiness size={14} />{job.level}</span></div>
                <p className="job-description">{job.description}</p>
                <div className="job-skills">{job.matched_skills.slice(0, 4).map((skill) => <span className="matched-chip" key={skill}><Check size={11} />{skill}</span>)}</div>
                {job.missing_skills.length > 0 && <p className="growth-note">Grow your fit: {job.missing_skills.slice(0, 2).join(", ")}</p>}
                <a className="job-link" href={`https://www.linkedin.com/jobs/search/?keywords=${encodeURIComponent(job.title)}`} target="_blank" rel="noreferrer">Explore role <ArrowUpRight size={15} /></a>
              </article>)}
            </div>
          </section>
        )}

        <section id="how-it-works" className="how-section">
          <span className="eyebrow">A BETTER WAY TO FIND YOUR FIT</span>
          <div className="how-content"><h2>Start with what<br />makes you, <em>you.</em></h2><p>Job titles can be limiting. Your skills aren’t. Skillroute helps you see the bigger picture—one thoughtful match at a time.</p><a href="#matcher" className="text-link">Let’s get started <ArrowRight size={16} /></a></div>
          <span className="how-number">01 <span>— 03</span></span>
        </section>
      </main>
      <footer className="footer"><a className="brand" href="#"><span className="brand-mark"><Target size={17} /></span><span>skillroute</span></a><span>Good work finds you.</span><span>Thoughtful matches. Better next steps.</span></footer>
    </div>
  );
}

export default App;
