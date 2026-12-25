# create the project (Android + iOS only)
flutter create --org com.devbridge --project-name devbridge --platforms=android,ios app

cd app

# state + routing + core deps
flutter pub add flutter_riverpod go_router flutter_secure_storage dio

# code-gen + models
flutter pub add freezed_annotation json_annotation
flutter pub add --dev build_runner freezed json_serializable

# domain-specific UI
flutter pub add fl_chart flutter_code_editor

# local cache (pick one — Isar is faster, Hive is simpler)
flutter pub add hive hive_flutter <<

# network awareness
flutter pub add connectivity_plus

# push (optional — skip if backend handles all notifications)
flutter pub add firebase_core firebase_messaging

cd ..