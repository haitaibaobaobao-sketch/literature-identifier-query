// 页面交互：搜索模式、复制、摘要展开、排序、BibTeX 弹窗

"use strict";

const App = {
    DOI_START: /^10\.\d{4,}/,
    DOI_FULL: /^10\.\d{4,}\/.+/,

    boot() {
        this.bindModeTabs();
        this.bindSearchForm();
        this.bindCopyDelegation();
        this.bindAbstractToggle();
        this.bindSortSelect();
        this.bindBibtexExport();
        this.bindBibtexDialog();
    },

    // ---------- 关键词 / DOI 模式 ----------

    bindModeTabs() {
        const tabs = document.querySelectorAll(".mode-tab");
        const input = document.getElementById("searchInput");
        const hint = document.getElementById("searchHint");

        if (!tabs.length || !input) {
            return;
        }

        tabs.forEach((tab) => {
            tab.addEventListener("click", () => this.activateTab(tab, tabs, input, hint));
        });

        input.addEventListener("input", () => {
            if (!this.DOI_START.test(input.value.trim())) {
                return;
            }
            tabs.forEach((tab) => {
                const isDoi = tab.getAttribute("data-mode") === "doi";
                tab.classList.toggle("active", isDoi);
            });
        });
    },

    activateTab(tab, tabs, input, hint) {
        tabs.forEach((item) => item.classList.remove("active"));
        tab.classList.add("active");

        const doiMode = tab.getAttribute("data-mode") === "doi";
        if (doiMode) {
            input.placeholder = "输入DOI，例如：10.1000/xyz123";
            if (hint) {
                hint.textContent = "输入完整的DOI编号，直接查询论文详细信息";
            }
        } else {
            input.placeholder = "输入关键词搜索相关论文...";
            if (hint) {
                hint.textContent = "输入论文标题、作者或关键词，查找相关文献的DOI";
            }
        }

        input.focus();
    },

    // ---------- 搜索表单 ----------

    bindSearchForm() {
        const form = document.getElementById("searchForm");
        if (!form) {
            return;
        }

        form.addEventListener("submit", (event) => {
            const input = document.getElementById("searchInput");
            const keyword = input ? input.value.trim() : "";

            if (!keyword) {
                event.preventDefault();
                return;
            }

            const active = document.querySelector(".mode-tab.active");
            const mode = active ? active.getAttribute("data-mode") : "keyword";

            if (mode === "doi" && this.DOI_FULL.test(keyword)) {
                event.preventDefault();
                window.location.href = "/doi/" + encodeURIComponent(keyword);
                return;
            }

            this.showSearching();
        });
    },

    showSearching() {
        const label = document.querySelector(".search-btn-text");
        const spinner = document.querySelector(".search-btn-loading");
        const button = document.getElementById("searchBtn");

        if (label) {
            label.style.display = "none";
        }
        if (spinner) {
            spinner.style.display = "inline";
            spinner.innerHTML = '<span class="loading-spinner"></span>搜索中...';
        }
        if (button) {
            button.disabled = true;
        }
    },

    // ---------- 复制 ----------

    bindCopyDelegation() {
        document.addEventListener("click", (event) => {
            const trigger = event.target.closest(".copy-doi-btn, .btn-copy");
            if (!trigger) {
                return;
            }
            const doi = trigger.getAttribute("data-doi");
            if (doi) {
                this.copyText(doi, trigger);
            }
        });
    },

    async copyText(text, trigger) {
        if (navigator.clipboard && navigator.clipboard.writeText) {
            try {
                await navigator.clipboard.writeText(text);
                this.markCopied(trigger);
                return;
            } catch (error) {
                // 剪贴板权限被拒绝时退回旧方法
            }
        }
        this.legacyCopy(text, trigger);
    },

    legacyCopy(text, trigger) {
        const holder = document.createElement("textarea");
        holder.value = text;
        holder.style.position = "fixed";
        holder.style.opacity = "0";
        document.body.appendChild(holder);
        holder.select();

        try {
            document.execCommand("copy");
            this.markCopied(trigger);
        } catch (error) {
            alert("复制失败，请手动复制：" + text);
        }

        document.body.removeChild(holder);
    },

    markCopied(trigger) {
        const previous = trigger.textContent;
        trigger.textContent = "已复制";
        trigger.classList.add("copied");

        setTimeout(() => {
            trigger.textContent = previous;
            trigger.classList.remove("copied");
        }, 1500);
    },

    // ---------- 摘要展开 ----------

    bindAbstractToggle() {
        document.addEventListener("click", (event) => {
            if (!event.target.classList.contains("abstract-toggle")) {
                return;
            }

            const button = event.target;
            const block = button.previousElementSibling;
            if (!block) {
                return;
            }

            const fullText = block.getAttribute("data-full");
            if (!fullText) {
                return;
            }

            const expanded = button.getAttribute("data-expanded") === "true";
            if (expanded) {
                block.textContent = fullText.substring(0, 200) + "...";
                button.textContent = "展开全文";
                button.setAttribute("data-expanded", "false");
            } else {
                block.textContent = fullText;
                button.textContent = "收起";
                button.setAttribute("data-expanded", "true");
            }
        });
    },

    // ---------- 排序 ----------

    bindSortSelect() {
        const select = document.getElementById("sortSelect");
        if (!select) {
            return;
        }

        select.addEventListener("change", () => {
            const target = new URL(window.location.href);
            target.searchParams.set("sort", select.value);
            target.searchParams.set("page", "1");
            window.location.href = target.toString();
        });
    },

    // ---------- BibTeX ----------

    bindBibtexExport() {
        const button = document.querySelector(".btn-bibtex");
        if (!button) {
            return;
        }

        button.addEventListener("click", async () => {
            const doi = button.getAttribute("data-doi");
            if (!doi) {
                return;
            }

            const previous = button.textContent;
            button.textContent = "获取中...";
            button.disabled = true;

            try {
                const data = await this.requestBibtex(doi);
                const box = document.getElementById("bibtexText");
                const modal = document.getElementById("bibtexModal");
                if (box && modal) {
                    box.value = data.bibtex || "暂无BibTeX数据";
                    modal.style.display = "flex";
                }
            } catch (error) {
                alert("获取BibTeX引用失败，请稍后重试");
            } finally {
                button.textContent = previous;
                button.disabled = false;
            }
        });
    },

    async requestBibtex(doi) {
        const response = await fetch("/api/bibtex/" + encodeURIComponent(doi));
        if (!response.ok) {
            throw new Error("BibTeX request failed");
        }
        return response.json();
    },

    bindBibtexDialog() {
        const modal = document.getElementById("bibtexModal");
        if (!modal) {
            return;
        }

        const closeButton = document.getElementById("modalClose");
        if (closeButton) {
            closeButton.addEventListener("click", () => {
                modal.style.display = "none";
            });
        }

        modal.addEventListener("click", (event) => {
            if (event.target === modal) {
                modal.style.display = "none";
            }
        });

        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape" && modal.style.display !== "none") {
                modal.style.display = "none";
            }
        });

        const copyButton = document.getElementById("copyBibtex");
        if (copyButton) {
            copyButton.addEventListener("click", () => {
                const box = document.getElementById("bibtexText");
                if (box) {
                    this.copyText(box.value, copyButton);
                }
            });
        }
    }
};

document.addEventListener("DOMContentLoaded", () => App.boot());
