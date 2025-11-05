#!/usr/bin/env python3
"""
Validation script to check if everything is set up correctly
"""
import os
import sys
from pathlib import Path


def check_file_exists(path: str, name: str) -> bool:
    """Check if a file exists"""
    if Path(path).exists():
        print(f"✅ {name} found at: {path}")
        return True
    else:
        print(f"❌ {name} NOT found at: {path}")
        return False


def check_env_var(var_name: str) -> bool:
    """Check if environment variable is set"""
    if value := os.getenv(var_name):
        print(f"✅ {var_name} is set")
        return True
    else:
        print(f"⚠️  {var_name} is NOT set (optional for testing)")
        return False


def validate_setup():
    """Run all validation checks"""
    print("\n" + "=" * 60)
    print("FOOD ORDERING BOT - SETUP VALIDATION")
    print("=" * 60 + "\n")

    # Check directory structure
    print("📁 Checking Directory Structure...")
    checks = [check_file_exists("config/config.py", "Config")]
    checks.append(check_file_exists("config/logger.py", "Logger"))
    checks.append(check_file_exists("actions/nlp_processor.py", "NLP Processor"))
    checks.append(
        check_file_exists("actions/response_generator.py", "Response Generator")
    )
    checks.append(check_file_exists("actions/intent_handler.py", "Intent Handler"))
    checks.append(check_file_exists("database/database.py", "Database"))
    checks.append(check_file_exists("telegram_bot.py", "Telegram Bot"))
    checks.append(check_file_exists("main.py", "Main Entry Point"))

    print("\n📋 Checking Rasa Files...")
    checks.append(check_file_exists("domain.yml", "Rasa Domain"))
    checks.append(check_file_exists("data/nlu.yml", "Rasa NLU Data"))
    checks.append(check_file_exists("config.yml", "Rasa Config"))

    print("\n🔧 Checking Configuration...")
    # Load config to check model path
    try:
        sys.path.insert(0, str(Path.cwd()))
        from config.config import Config

        model_path = Path(Config.RASA_MODEL_PATH)
        if model_path.exists():
            print(f"✅ Rasa Model found: {model_path}")
            checks.append(True)
        else:
            print(f"⚠️  Rasa Model NOT found: {model_path}")
            print("   Run 'rasa train nlu' to create the model")
            checks.append(False)
    except Exception as e:
        print(f"❌ Error loading config: {e}")
        checks.append(False)

    print("\n🔑 Checking Environment Variables...")
    env_checks = [check_env_var("TELEGRAM_BOT_TOKEN")]
    env_checks.append(check_env_var("OPENROUTER_API_KEY"))

    # Summary
    print("\n" + "=" * 60)
    print("VALIDATION SUMMARY")
    print("=" * 60)
    passed = sum(checks)
    total = len(checks)
    env_passed = sum(env_checks)
    env_total = len(env_checks)

    print(f"\nCore Checks: {passed}/{total} passed")
    print(f"Environment Variables: {env_passed}/{env_total} set")

    if passed == total:
        print("\n🎉 Setup is COMPLETE! Ready to run the bot.")
        if env_passed < env_total:
            print("\n⚠️  Note: Set environment variables before running:")
            print("   export TELEGRAM_BOT_TOKEN='your_token'")
            print("   export OPENROUTER_API_KEY='your_key'")
        return True
    else:
        print(f"\n❌ Setup is INCOMPLETE. Please fix {total - passed} issues above.")
        return False


if __name__ == "__main__":
    success = validate_setup()
    sys.exit(0 if success else 1)
