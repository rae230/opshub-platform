export default {
	webServer: process.env.STACK_URL ? undefined : {
		command: "npm run dev -- --strictPort",
		url: "http://localhost:5173",
	},
	use: { baseURL: process.env.STACK_URL || "http://localhost:5173" },
	timeout: 15000,
};
