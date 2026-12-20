import styles from "./HomeFab.module.css";

interface HomeFabProps {
	onClick: () => void;
}

export default function HomeFab({ onClick }: HomeFabProps) {
	return (
		<button type="button" className={styles.fab} aria-label="Home" onClick={onClick}>
			🏡
		</button>
	);
}
