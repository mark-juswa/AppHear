// Copy to config.js (git-ignored) and fill in the Supabase project the Android app uses
// (SUPABASE_URL / SUPABASE_ANON_KEY in android/gradle.properties). The anon key is meant for browsers:
// row-level security in supabase/migrations decides what it can read and write.
window.APPHEAR_RECEIVER_CONFIG = {
  supabaseUrl: "https://YOUR-PROJECT.supabase.co",
  supabaseAnonKey: "YOUR-ANON-KEY",
};
