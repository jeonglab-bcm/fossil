suppressPackageStartupMessages(library(corscor))
d <- readRDS(commandArgs(TRUE)[1])  # golub.rds of PREPARE
x <- d$x; y <- d$y
mn <- apply(x, 1, min); mx <- apply(x, 1, max)
fl <- abs(x - mn) < 1e-9; ce <- abs(x - mx) < 1e-9
cat("floor values per array:", range(rowSums(fl)), " ceiling:", range(rowSums(ce)), " genes with any floor:", sum(colSums(fl) > 0), "\n")
pub <- rbind(c(2854,1268),c(2427,716),c(3359,1991),c(3387,1268),c(3260,1000),c(2678,1026),c(1000,886),c(1109,324),c(3554,1000),c(3381,869),c(3081,1030),c(2958,1887))
cat("floor counts of published genes:", colSums(fl)[unique(c(pub))], "\n")
cat("floor counts of our top genes:", colSums(fl)[c(1000,2399,1179,2177,2765,819,881,1268,3539,2204,3309,835,1138)], "\n")
x2 <- x; x2[fl] <- -99; x2[ce] <- 99
f <- corscor(x2, y, "onoff"); tp <- top_pairs(f, 14)
tp$pub <- paste(tp$gene1, tp$gene2) %in% paste(pmin(pub[,1],pub[,2]), pmax(pub[,1],pub[,2]))
print(tp[, c("gene1","gene2","score","rho0","rho1","pub")], digits = 3)
# drop genes with any floor value
keep <- which(colSums(fl) == 0)
f <- corscor(x[, keep], y, "onoff"); tp <- top_pairs(f, 14); tp$gene1 <- keep[tp$gene1]; tp$gene2 <- keep[tp$gene2]
tp$pub <- paste(tp$gene1, tp$gene2) %in% paste(pmin(pub[,1],pub[,2]), pmax(pub[,1],pub[,2]))
print(tp[, c("gene1","gene2","score","rho0","rho1","pub")], digits = 3)
