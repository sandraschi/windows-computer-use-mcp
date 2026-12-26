use serde::Serialize;
use std::fs;
use std::path::{Path, PathBuf};

const SERVER_KEY: &str = "windows-computer-use-mcp";
const MCP_URL: &str = "http://127.0.0.1:11290/mcp";

fn cursor_config_path() -> Option<PathBuf> {
    std::env::var("USERPROFILE")
        .ok()
        .map(|home| PathBuf::from(home).join(".cursor").join("mcp.json"))
}

fn claude_config_path() -> Option<PathBuf> {
    std::env::var("APPDATA")
        .ok()
        .map(|appdata| {
            PathBuf::from(appdata)
                .join("Claude")
                .join("claude_desktop_config.json")
        })
}

/// An unreadable config is an error, never an empty one: writing that back would wipe the
/// user's other servers.
fn read_config(path: &Path) -> Result<serde_json::Value, String> {
    if !path.exists() {
        return Ok(serde_json::json!({}));
    }
    let content =
        fs::read_to_string(path).map_err(|e| format!("read {}: {e}", path.display()))?;
    let content = content.trim_start_matches('\u{feff}');
    if content.trim().is_empty() {
        return Ok(serde_json::json!({}));
    }
    serde_json::from_str(content)
        .map_err(|e| format!("{} is not valid JSON, left unchanged: {e}", path.display()))
}

/// Claude Desktop only accepts servers it can start, so it gets the bundled backend over stdio.
fn claude_entry() -> Result<serde_json::Value, String> {
    let exe = std::env::current_exe().map_err(|e| format!("locate app: {e}"))?;
    let backend = exe
        .parent()
        .map(|dir| dir.join("resources").join("windows-computer-use-backend.exe"))
        .filter(|path| path.exists())
        .ok_or_else(|| "bundled backend not found next to the app".to_string())?;
    Ok(serde_json::json!({ "command": backend.display().to_string(), "args": [] }))
}

fn cursor_entry() -> serde_json::Value {
    serde_json::json!({ "url": MCP_URL })
}

fn write_config(path: &Path, value: &serde_json::Value) -> Result<(), String> {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).map_err(|e| format!("create config dir: {e}"))?;
    }
    let serialized =
        serde_json::to_string_pretty(value).map_err(|e| format!("serialize config: {e}"))?;
    fs::write(path, format!("{serialized}\n")).map_err(|e| format!("write config: {e}"))
}

fn is_registered_in_config(path: &Path, expected: &serde_json::Value) -> bool {
    read_config(path)
        .ok()
        .and_then(|root| root.get("mcpServers")?.get(SERVER_KEY).cloned())
        .as_ref()
        == Some(expected)
}

fn register_in_config(path: &Path, entry: serde_json::Value) -> Result<(), String> {
    let mut root = read_config(path)?;
    let object = root
        .as_object_mut()
        .ok_or_else(|| "config root must be a JSON object".to_string())?;

    if !object.contains_key("mcpServers") {
        object.insert("mcpServers".into(), serde_json::json!({}));
    }

    let servers = object
        .get_mut("mcpServers")
        .and_then(|value| value.as_object_mut())
        .ok_or_else(|| "mcpServers must be a JSON object".to_string())?;

    servers.insert(SERVER_KEY.into(), entry);

    if path.exists() {
        fs::copy(path, path.with_extension("json.windows-computer-use.bak"))
            .map_err(|e| format!("back up {}: {e}", path.display()))?;
    }
    write_config(path, &root)
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub struct McpRegistrationStatus {
    pub mcp_url: String,
    pub cursor_registered: bool,
    pub claude_registered: bool,
    pub cursor_config_path: Option<String>,
    pub claude_config_path: Option<String>,
}

#[tauri::command]
pub fn get_mcp_registration_status() -> McpRegistrationStatus {
    let cursor_path = cursor_config_path();
    let claude_path = claude_config_path();

    McpRegistrationStatus {
        mcp_url: MCP_URL.into(),
        cursor_registered: cursor_path
            .as_ref()
            .is_some_and(|path| is_registered_in_config(path, &cursor_entry())),
        claude_registered: claude_path
            .as_ref()
            .zip(claude_entry().ok())
            .is_some_and(|(path, entry)| is_registered_in_config(path, &entry)),
        cursor_config_path: cursor_path.map(|path| path.display().to_string()),
        claude_config_path: claude_path.map(|path| path.display().to_string()),
    }
}

#[tauri::command]
pub fn register_mcp_clients(cursor: bool, claude: bool) -> Result<String, String> {
    let mut updated = Vec::new();
    let mut skipped = Vec::new();

    if cursor {
        match cursor_config_path() {
            Some(path) => {
                register_in_config(&path, cursor_entry())?;
                updated.push("Cursor");
            }
            None => return Err("USERPROFILE is not set".into()),
        }
    } else {
        skipped.push("Cursor");
    }

    if claude {
        match claude_config_path() {
            Some(path) => {
                register_in_config(&path, claude_entry()?)?;
                updated.push("Claude Desktop");
            }
            None => return Err("APPDATA is not set".into()),
        }
    } else {
        skipped.push("Claude Desktop");
    }

    if updated.is_empty() {
        return Err("Select at least one MCP client".into());
    }

    let mut message = format!("Registered windows-computer-use-mcp in {}", updated.join(" and "));
    if !skipped.is_empty() {
        message.push_str(&format!(" (skipped {})", skipped.join(", ")));
    }
    Ok(message)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn temp_config(name: &str, text: &str) -> PathBuf {
        let path = std::env::temp_dir().join(format!("wcu-{}-{name}.json", std::process::id()));
        fs::write(&path, text).unwrap();
        path
    }

    #[test]
    fn keeps_other_servers() {
        let path = temp_config(
            "keep",
            "\u{feff}{\"theme\":1,\"mcpServers\":{\"a\":{\"command\":\"uv\",\"args\":[\"x\"],\"env\":{\"K\":\"v\"}}}}",
        );
        register_in_config(&path, cursor_entry()).unwrap();
        let root = read_config(&path).unwrap();
        assert_eq!(root["theme"], 1);
        assert_eq!(root["mcpServers"]["a"]["env"]["K"], "v");
        assert!(is_registered_in_config(&path, &cursor_entry()));
    }

    #[test]
    fn leaves_an_unparseable_config_alone() {
        let text = "{ // comment\n \"mcpServers\": {} }";
        let path = temp_config("bad", text);
        assert!(register_in_config(&path, cursor_entry()).is_err());
        assert_eq!(fs::read_to_string(&path).unwrap(), text);
    }
}
