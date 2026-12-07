"""
run.py
ShopSmart Retail - Application entry point.

Usage:
    python run.py              # Start the application
    python run.py --train      # Train model first, then start
    python run.py --generate   # Generate dataset only
"""

import os
import sys
import argparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)


def main():
    parser = argparse.ArgumentParser(description="ShopSmart Retail AI System")
    parser.add_argument("--train", action="store_true", help="Train model before starting server")
    parser.add_argument("--generate", action="store_true", help="Generate dataset only")
    parser.add_argument("--host", default="127.0.0.1", help="Host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=5000, help="Port (default: 5000)")
    args = parser.parse_args()

    # Ensure log directory
    os.makedirs(os.path.join(BASE_DIR, "logs"), exist_ok=True)

    if args.generate:
        print("Generating synthetic dataset...")
        from ml.generate_dataset import generate_dataset
        out = os.path.join(BASE_DIR, "dataset", "raw", "products.csv")
        df = generate_dataset(5000, out)
        print(f"Dataset generated: {len(df)} records → {out}")
        return

    if args.train:
        print("\n" + "=" * 60)
        print("  SHOPSMART RETAIL - TRAINING MODE")
        print("=" * 60)
        from ml.train_model import run_training_pipeline
        result = run_training_pipeline()
        if result["success"]:
            print(f"\n✓ Training Complete!")
            print(f"  Best Model : {result['best_model']}")
            print(f"  Accuracy   : {result['accuracy']:.4f} ({result['accuracy']:.2%})")
            print(f"  F1 Score   : {result['f1_score']:.4f}")
            print(f"  Version    : {result['version']}")
        else:
            print(f"\n✗ Training failed: {result.get('message', 'Unknown error')}")
            sys.exit(1)

    print("\n" + "=" * 60)
    print("  SHOPSMART RETAIL - AI CLASSIFICATION SYSTEM")
    print("=" * 60)
    print(f"  Server    : http://{args.host}:{args.port}")
    print(f"  Dashboard : http://{args.host}:{args.port}/dashboard")
    print(f"  API Docs  : http://{args.host}:{args.port}/api/health")
    print("=" * 60 + "\n")

    from backend.app import create_app
    app = create_app()
    app.run(host=args.host, port=args.port, debug=True, use_reloader=False)


if __name__ == "__main__":
    main()
