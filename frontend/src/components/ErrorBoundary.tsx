import { Component, type ErrorInfo, type ReactNode } from "react";

interface ErrorBoundaryProps {
	children: ReactNode;
}

interface ErrorBoundaryState {
	error: Error | null;
}

export default class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
	state: ErrorBoundaryState = { error: null };

	static getDerivedStateFromError(error: Error): ErrorBoundaryState {
		return { error };
	}

	componentDidCatch(error: Error, info: ErrorInfo): void {
		console.error("Uncaught render error", error, info);
	}

	render(): ReactNode {
		const { error } = this.state;
		if (error !== null) {
			return (
				<main className="page">
					<div className="story-error" role="alert">
						<p className="story-error-text">Something went wrong.</p>
						<p className="story-error-text">{error.message}</p>
					</div>
				</main>
			);
		}
		return this.props.children;
	}
}
