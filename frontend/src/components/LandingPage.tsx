interface LandingPageProps {
	onOpenStories: () => void;
}

export default function LandingPage({ onOpenStories }: LandingPageProps) {
	return (
		<main className="page">
			<h1>Tutor</h1>
			<nav aria-label="Main">
				<a
					href="#stories"
					onClick={(event) => {
						event.preventDefault();
						onOpenStories();
					}}
				>
					Stories
				</a>
			</nav>
		</main>
	);
}
