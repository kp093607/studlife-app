import React from "react";

class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, message: "" };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, message: error?.message || "Unexpected rendering error." };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="container py-5">
          <div className="sl-card text-center py-5">
            <h2 className="mb-2">Something went wrong in this workspace view</h2>
            <p className="text-muted mb-4">{this.state.message}</p>
            <button
              type="button"
              className="sl-btn-primary"
              onClick={() => {
                this.setState({ hasError: false, message: "" });
                window.location.reload();
              }}
            >
              Reload STUDLIFE
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

export default ErrorBoundary;
