//! kasi-log — tiny logger for Kasidit hooks.
//!
//!   kasi-log prompt        UserPromptSubmit: read hook JSON on stdin, append the prompt
//!                          to logs/YYYY-MM-DD.jsonl; complaint-like prompts also go to
//!                          feedback.jsonl. Prints nothing, never blocks, always exits 0.
//!   kasi-log recent [n]    SessionStart: print the last n (default 5) feedback lines as context.
//!   kasi-log stats         Feedback count per day.
//!
//! Store: $KASIDIT_CENTER or ~/.claude/skills/kasidit/center

use serde_json::{json, Value};
use std::fs::{self, OpenOptions};
use std::io::{Read, Write};
use std::path::PathBuf;
use std::time::{SystemTime, UNIX_EPOCH};

const MAX_PROMPT: usize = 4000;
const MAX_FEEDBACK_LEN: usize = 500;
const SIGNALS: &[&str] = &[
    "stupid", "wrong", "not work", "doesn't work", "still", "again", "why u", "why not", "why you",
    "why it", "why now", "bug", "r u ", "fuck", "fuk", "too slow", "slow", "you said", "u said",
    "ไม่ใช่", "ผิด", "ทำไม", "บอกแล้ว", "อีกแล้ว", "ยังไม่", "ยังช้า", "พัง", "ช้า", "ไม่ต้องถาม",
    "อย่า", "ห้าม", "จำไว้", "โง่",
];

fn center() -> PathBuf {
    if let Ok(p) = std::env::var("KASIDIT_CENTER") {
        return PathBuf::from(p);
    }
    let home = std::env::var("HOME").unwrap_or_else(|_| ".".into());
    PathBuf::from(home).join(".claude/skills/kasidit/center")
}

/// UTC "YYYY-MM-DDTHH:MM:SSZ" without a date crate (civil-from-days).
fn now_iso() -> String {
    let secs = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs() as i64).unwrap_or(0);
    let (days, rem) = (secs.div_euclid(86400), secs.rem_euclid(86400));
    let z = days + 719_468;
    let era = z.div_euclid(146_097);
    let doe = z - era * 146_097;
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146_096) / 365;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1;
    let m = if mp < 10 { mp + 3 } else { mp - 9 };
    let y = yoe + era * 400 + if m <= 2 { 1 } else { 0 };
    format!("{:04}-{:02}-{:02}T{:02}:{:02}:{:02}Z", y, m, d, rem / 3600, rem % 3600 / 60, rem % 60)
}

fn append(path: &PathBuf, v: &Value) {
    if let Some(dir) = path.parent() {
        let _ = fs::create_dir_all(dir);
    }
    if let Ok(mut f) = OpenOptions::new().create(true).append(true).open(path) {
        let _ = writeln!(f, "{}", v);
    }
}

fn truncate(s: &str, max: usize) -> String {
    if s.chars().count() <= max { s.to_string() } else { s.chars().take(max).collect::<String>() + " …[trimmed]" }
}

fn is_feedback(p: &str) -> Option<Vec<&'static str>> {
    let t = p.trim();
    if t.is_empty() || t.starts_with('<') || t.chars().count() > MAX_FEEDBACK_LEN {
        return None;
    }
    let low = t.to_lowercase();
    let hits: Vec<&str> = SIGNALS.iter().copied().filter(|k| low.contains(k)).collect();
    if hits.is_empty() { None } else { Some(hits) }
}

fn cmd_prompt() {
    let mut buf = String::new();
    let _ = std::io::stdin().read_to_string(&mut buf);
    let Ok(v) = serde_json::from_str::<Value>(&buf) else { return };
    let prompt = v["prompt"].as_str().unwrap_or("");
    if prompt.trim().is_empty() {
        return;
    }
    let ts = now_iso();
    let cwd = v["cwd"].as_str().unwrap_or("");
    let session = v["session_id"].as_str().unwrap_or("");
    let c = center();
    append(&c.join("logs").join(format!("{}.jsonl", &ts[..10])),
        &json!({"ts": ts, "session": session, "cwd": cwd, "prompt": truncate(prompt, MAX_PROMPT)}));
    if let Some(hits) = is_feedback(prompt) {
        append(&c.join("feedback.jsonl"),
            &json!({"ts": ts, "session": session, "cwd": cwd, "signals": hits, "text": prompt.trim()}));
    }
}

fn read_feedback() -> Vec<Value> {
    fs::read_to_string(center().join("feedback.jsonl")).unwrap_or_default()
        .lines().filter_map(|l| serde_json::from_str(l).ok()).collect()
}

fn cmd_recent(n: usize) {
    let all = read_feedback();
    if all.is_empty() {
        return;
    }
    println!("[kasidit feedback] Kasidit's latest complaints — do not repeat these mistakes:");
    for v in &all[all.len().saturating_sub(n)..] {
        let proj = v["cwd"].as_str().unwrap_or("").rsplit('/').next().unwrap_or("");
        println!("- {} ({}) {}", &v["ts"].as_str().unwrap_or("")[..10.min(v["ts"].as_str().unwrap_or("").len())],
            proj, truncate(v["text"].as_str().unwrap_or("").replace('\n', " ").as_str(), 200));
    }
}

fn cmd_stats() {
    let mut days: std::collections::BTreeMap<String, usize> = Default::default();
    for v in read_feedback() {
        let d = v["ts"].as_str().unwrap_or("").chars().take(10).collect::<String>();
        *days.entry(d).or_default() += 1;
    }
    for (d, n) in days {
        println!("{d} {n}");
    }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    match args.get(1).map(String::as_str) {
        Some("prompt") => cmd_prompt(),
        Some("recent") => cmd_recent(args.get(2).and_then(|s| s.parse().ok()).unwrap_or(5)),
        Some("stats") => cmd_stats(),
        _ => eprintln!("usage: kasi-log prompt | recent [n] | stats"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn detects_complaints() {
        assert!(is_feedback("please test before confirm stupid").is_some());
        assert!(is_feedback("ทำไมลบ stores list").is_some());
        assert!(is_feedback("deploy now").is_none());
        assert!(is_feedback("<system-reminder> why").is_none());
    }
    #[test]
    fn iso_shape() {
        let t = now_iso();
        assert_eq!(t.len(), 20);
        assert!(t.starts_with("20"));
    }
}
