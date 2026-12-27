mod host;

use host::{same_origin, OwnedHost};
use std::{path::PathBuf, sync::Mutex, time::Duration};
use tauri::{Manager, WebviewUrl, WebviewWindowBuilder};

fn runtime_path(name: &str) -> Result<PathBuf, std::io::Error> {
    std::env::var_os(name)
        .map(PathBuf::from)
        .filter(|path| path.is_absolute())
        .ok_or_else(|| {
            std::io::Error::new(
                std::io::ErrorKind::InvalidInput,
                format!("Set {name} to an absolute runtime path."),
            )
        })
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let node = runtime_path("DSH_TAURI_NODE")?;
    let cli = runtime_path("DSH_TAURI_CLI")?;
    let app = tauri::Builder::default()
        .setup(move |app| {
            let home = app.path().app_data_dir()?.join("harness");
            let (host, login_url) = OwnedHost::launch(&node, &cli, &home, Duration::from_secs(90))
                .map_err(std::io::Error::other)?;
            app.manage(Mutex::new(host));
            let origin = login_url.clone();
            WebviewWindowBuilder::new(app, "main", WebviewUrl::External(login_url))
                .title("DeepSeek Harness Lite (Experiment)")
                .inner_size(1180.0, 800.0)
                .incognito(true)
                .on_navigation(move |target| same_origin(target, &origin))
                .on_new_window(|_, _| tauri::webview::NewWindowResponse::Deny)
                .build()?;
            Ok(())
        })
        .on_window_event(|window, event| {
            if window.label() == "main" && matches!(event, tauri::WindowEvent::Destroyed) {
                window.app_handle().exit(0);
            }
        })
        .build(tauri::generate_context!())?;
    app.run(|app, event| {
        if let tauri::RunEvent::Exit = event {
            if let Some(state) = app.try_state::<Mutex<OwnedHost>>() {
                if let Ok(mut host) = state.lock() {
                    host.stop();
                }
            }
        }
    });
    Ok(())
}
